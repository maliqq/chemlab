# Git workflow

## Triggers

### Approved `/plan`

After a plan is approved:

1. Create a PR branch and open a pull request.
2. Wait for approval.
3. Merge the PR.
4. Deploy.
5. Run E2E checks, including smoke tests.

### `/goal`

1. Create branches for the related work.
2. Auto-merge all related work when it is complete.
3. Deploy.
4. Run E2E checks, including smoke tests.

### Simple executable or documentation prompt

If the request can be executed directly and is simple, or is a documentation-only change:

- Commit to `main`.
- Push to `main`.

### Everything else

Keep the work on a PR branch instead of pushing directly to `main`.

## Don'ts

- Don't leave created branches abandoned after switching tasks.
- Before switching tasks, merge, close, or delete every branch created for the previous task.
