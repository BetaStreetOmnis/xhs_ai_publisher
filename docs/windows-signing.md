# Code signing policy

The local Windows v2.0.0-rc.3 review build is unsigned. On 2026-12-21 the extracted ZIP passed launch, editing, draft recovery and export tests on Windows 11 with Smart App Control already off. Application Control blocked an earlier unsigned build on 2026-12-14. Testing the signed ZIP with Smart App Control enabled remains pending. Only releases explicitly marked as signed in their release notes should be treated as signed.

## Release process

The proposed approver is the [repository owner](https://github.com/BetaStreetOmnis). Maintainers review contributions and the release commit. Each signing request requires separate approval. The approval covers only `XHS-AI-Publisher.exe` built by GitHub Actions from that commit. Third-party libraries retain their upstream signatures. The final ZIP must contain the verified executable and pass the extracted application test.

## Data and removal

The coffee sample renders locally. The optional desktop form assistant opens a separate temporary browser session. Once the author confirms the account it transfers the current images, title and caption to Xiaohongshu. The author alone submits the post. The app does not import an existing Chrome session. The editor loads cached trends at startup. Opening the trend list from the editor requests fresh data. Timed refresh runs only while the trend page is visible and automatic refresh is enabled. These requests contact Weibo, Baidu, Toutiao and Bilibili. Link imports contact the source site and image hosts. AI generation, including scheduled draft generation, sends input to the model service selected by the user's settings or environment. Review that service's privacy policy before sending private material.

To remove the portable app, quit it and delete the extracted folder. Keep the data folder if you need existing drafts or settings. To remove those as well, back up the files you want to keep before deleting the application data folder (default `%USERPROFILE%\.xhs_system`, or the configured `XHS_DATA_DIR`).

## Maintainer setup

1. Confirm the signing roles, multi-factor authentication, project eligibility and publication requirements in the [SignPath Foundation terms](https://signpath.org/terms). Apply using the [project application](https://signpath.org/apply). Add the required provider attribution once approved.
2. In SignPath, name the [artifact definition](windows-signpath.xml) `windows-github-zip`. Require GitHub provenance, manual approval and protected version tags. Review the commit, product and four-part file version before approval.
3. In the protected GitHub environment `windows-signing-release`, set the submitter secret `SIGNPATH_API_TOKEN` and variables `SIGNPATH_ORGANIZATION_ID`, `SIGNPATH_PROJECT_SLUG`, `SIGNPATH_SIGNING_POLICY_SLUG`. Use an approved publicly trusted production policy. Keep test credentials in the separate review environment.
4. A branch build creates unsigned test artifacts only. Version tags always require signing. A missing policy, `test-signing`, a tag/checkout mismatch or an invalid Authenticode status stops the Windows package. The workflow compares the extracted file to the signed executable and runs the isolated export smoke test.
5. Before publishing the draft, verify the final ZIP on a Windows PC with Smart App Control enabled. Check the publisher, all extracted libraries and the sample export. Never lower host protection for an acceptance test.

The [December test signing run](https://github.com/BetaStreetOmnis/xhs_ai_publisher/actions/runs/50775359289) used a test certificate. It does not establish public trust for any downloadable ZIP.
