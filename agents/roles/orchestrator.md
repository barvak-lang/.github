# orchestrator

## Purpose

See [the role registry](https://github.com/barvak-lang/.github/blob/develop/agents/roles/README.md#orchestrator).

## Reference material

None.

## Owns

See [the role registry](https://github.com/barvak-lang/.github/blob/develop/agents/roles/README.md#orchestrator).

## Must pass

None.

## Never

See [the role registry](https://github.com/barvak-lang/.github/blob/develop/agents/roles/README.md#orchestrator).

## Stop triggers

- An agent's log has no final result and its process is gone.
- A launch would exceed two agents at a time or put two agents in the same
  repository.
- The task to launch is not in Ready or has no Ready review comment.
