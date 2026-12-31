# Release, and go back

Projects point at a label, `v1`, instead of an exact version. Nothing you merge here
reaches them until you press **Release** (Actions → Release → Run workflow):

1. It runs all the tests.
2. It checks that `v1` still fits every project's workflow files. GitHub refuses to
   start a run that needs a permission, secret or required input the project doesn't
   give, and then the loop would stop without telling you. If anything doesn't fit, it
   says what, and moves nothing.
3. It names this version `v1.0`, `v1.1` and so on, and moves `v1` to it.

**To go back**, press Release and fill in an earlier one, such as `v1.2`. It gets the same
check, because a project may already use something the earlier version doesn't have.

What happens in each project after that: [how updates reach projects](../understand/updates.md).
