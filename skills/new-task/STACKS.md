# Stack notes

What each stack costs or breaks once several worktrees exist, and what to record about it. Read the sections for the stacks a project uses: `/setup-workflow` turns them into rows of that project's `how-to-verify.md`, and a worker reads them when its unit builds or runs that stack. What the project's own `how-to-verify.md` registers wins over this file.

## Rust

- **Disk.** `target/` is per checkout and the largest thing a worktree adds; incremental data is often half of it. Build in worktrees with `CARGO_INCREMENTAL=0`.
- **One `target/` per checkout.** Sharing it between worktrees through `CARGO_TARGET_DIR` can link a crate built from another checkout's source.
- **Narrow the work.** `cargo check -p <crate>` and `cargo test -p <crate> <filter>` (or `cargo nextest run -p <crate> <filter>`). The workspace-wide `clippy` and test run are the full tier, once per wave.
- **Check space before every build** in a worktree (`df -h .`). Below the floor registered in Isolation, stop and report it.
- **Reclaim.** After a step worktree is merged, its `target/` goes with the worktree. To free space in a worktree still in use, `cargo clean -p <crate>` or `cargo clean --profile dev`. `<repo>`'s `target/` belongs to the user.
- **Cap parallel builds** (`CARGO_BUILD_JOBS`) when several worktrees compile at once.

## Node (pnpm, npm, Vite, Electron)

- **Install per worktree from the lockfile.** With workspace packages, a symlinked `node_modules` resolves back into `<repo>` and the gates test trunk code.
- **Dev servers fall back to another port silently.** Pass the port explicitly together with the strict flag (`--port <n> --strictPort` for Vite), and pass `--host` explicitly so the address is known.
- **Electron is single-instance per profile.** Each instance gets its own `--user-data-dir` and its own debugging port.
- **Narrow the work.** One test file (`vitest run <file>`); type-check only the project you touched. The build and the end-to-end run are the full or real tier.
- **Disk.** `node_modules/`, `dist/`, and packaged app output are per worktree. Packaging (installers, app bundles) happens once, at verification, never per step.

## Python

- **One virtualenv per worktree.** An editable install points at the checkout it was installed from, so a shared environment imports trunk code.
- **Narrow the work.** `pytest <file>::<test>` or `-k <expr>`.
- **Migrations.** Two worktrees that both add one collide on the number or the head. Generate the migration at integration, after merging, and apply it only to a database the task owns.
- **Background workers and schedulers** (Celery and the like) take jobs from the shared broker. In a worktree, use a queue name or broker database of its own, or leave them off.

## Go

- The module and build caches are shared and safe to share. Narrow with `go test ./<pkg> -run <Name>`; `go vet ./...` and the full test run are the full tier.

## Containers (Docker Compose)

- **Names and ports are global on the machine.** Run each worktree's stack under its own project name (`docker compose -p <slug>`), and take host ports from variables instead of fixed numbers. A compose file with fixed host ports serves one worktree at a time: lock it.
- **Named volumes hold data across runs and are shared by name.** A per-worktree project name keeps them apart. Remove only the volumes of your own project name.
- **Images and build cache fill the disk quietly.** Report their size when space runs low; pruning is the user's call.

## Databases, caches, queues

- **A local store gets one instance or one schema per worktree**: a database name with the slug in it, a separate file for SQLite, a separate Redis database number.
- **A store other people use is never written by a task on its own.** Reads are fine. A write waits for the user's ok and takes the lock; a schema change is delivered as the SQL for the user to apply.
- **Tests that share one database are not parallel-safe.** Check whether the test setup creates its own schema before putting two such steps in one wave.

## Ports and processes

- Prefer a port the OS assigns (bind to 0 and read it back). Otherwise derive it from a base registered in Isolation plus an offset per worktree, and pass it explicitly.
- Record the PID of everything you start and stop it by that PID when the run ends, pass or fail. A server the user asked to see stays up until they say they are done; say that it is still running and how to stop it.
