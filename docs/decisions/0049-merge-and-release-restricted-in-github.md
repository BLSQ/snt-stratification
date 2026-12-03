# 0049. Merging to `main`, full releases and template publishing are restricted in GitHub

Date: 2026-12-03
Status: Accepted (amends [0005](0005-no-codeowners.md) and [0045](0045-how-the-new-templates-are-published.md))

## Context

[ADR 0005](0005-no-codeowners.md) left review to convention: nothing in GitHub blocked an
unreviewed merge. About forty people have write access to this repository, so any of them could
merge to `main`, create a full release or run
[`push_templates.yaml`](../../.github/workflows/push_templates.yaml) by hand. A full release, or a
pre-release with its "pre-release" box unticked, publishes a template version to every workspace
subscribed to the new templates ([ADR 0045](0045-how-the-new-templates-are-published.md)). None of
this should be possible while the maintainer is away.

## Decision

1. **Merging to `main`.** The `main` ruleset requires a pull request with the `checks` and `pytest`
   CI jobs green, and blocks force-pushes and deleting the branch. Its *Restrict updates* rule lets
   only the people on its bypass list merge: @sPuntinG, @EstebanMontandon, and @bramj as backup when
   both are away. The two others bypass for pull requests only; @sPuntinG bypasses always, so can
   also push to `main` directly. Anyone else's pull request waits until one of the three merges it.
2. **Full-release tags.** The `full release tags` ruleset restricts creating every tag except
   `v0.*` and `v*-*`, with @sPuntinG alone on its bypass list. Anyone with write access can still
   cut a pre-release (`v0.x.y`, `vX.Y.Z-rc.N`).
3. **Template publishing.** The `push` job of `push_templates.yaml` runs in the GitHub environment
   `templates`. Each run waits for @sPuntinG to approve it, and repository admins cannot skip that.
   `OH_TEMPLATES_TOKEN` is a secret of that environment, not of the repository, and the environment
   accepts only runs from `main` or a `v*` tag.
4. **Still no `CODEOWNERS` file.** 0005 stands on that point. A domain reviewer for an analytics
   change ([`OWNERSHIP.md` §1](../OWNERSHIP.md#1-the-review-convention)) remains a convention.

## Consequences

- 0005's consequence "Nothing in GitHub blocks an unreviewed merge" no longer holds: every merge is
  done by one of three people. That person is not always the right domain reviewer.
- When all three are away, nothing merges. When @sPuntinG is away, no full release is cut and no
  template version is published.
- A pre-release whose "pre-release" box is unticked still fires `push_templates.yaml`; its push
  jobs wait for approval, and a run that should not publish is rejected.
- Repository admins can still change these settings. They bind everyone else.
- The settings live in GitHub, not in git. A recreated repository needs them set again, as
  [`release_strategy.md`](../bootstrap/release_strategy.md#who-can-release-and-publish-templates)
  lists them.

Source: discussion 2026-12-02 and 2026-12-03; settings read with `gh api` on 2026-12-03.
