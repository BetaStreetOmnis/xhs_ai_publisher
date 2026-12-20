# Code signing policy

The local Windows v2.0.0-rc.3 review build is unsigned. On a Windows 11 test PC, Smart App Control blocked its executable before startup. The source build passed the sample editing and export checks. Only releases explicitly marked as signed in their release notes should be treated as signed.

## Release process

The proposed approver is the [repository owner](https://github.com/BetaStreetOmnis). Maintainers review contributions and the release commit. Each signing request requires separate approval. The approval covers only `XHS-AI-Publisher.exe` built by GitHub Actions from that commit. Third-party libraries retain their upstream signatures. The final ZIP must contain the verified executable and pass the extracted application test.

## Data and removal

The coffee sample renders locally. The optional desktop form assistant opens a separate temporary browser session. Once the author confirms the account it transfers the current images, title and caption to Xiaohongshu. The author alone submits the post. The app does not import an existing Chrome session. The editor loads cached trends at startup. Opening the trend list from the editor requests fresh data. Timed refresh runs only while the trend page is visible and automatic refresh is enabled. These requests contact Weibo, Baidu, Toutiao and Bilibili. Link imports contact the source site and image hosts. AI generation, including scheduled draft generation, sends input to the model service selected by the user's settings or environment. Review that service's privacy policy before sending private material.

To remove the portable app, quit it and delete the extracted folder. Keep the data folder if you need existing drafts or settings. To remove those as well, back up the files you want to keep before deleting the application data folder (default `%USERPROFILE%\.xhs_system`, or the configured `XHS_DATA_DIR`).

## Maintainer setup

1. Confirm the signing roles, multi-factor authentication, project eligibility and publication requirements in the [SignPath Foundation terms](https://signpath.org/terms). Apply using the [project application](https://signpath.org/apply). Add the required provider attribution once approved.
2. Configure the project's default artifact definition using [windows-signpath.xml](windows-signpath.xml). Enable GitHub build verification and manual approval. Restrict source refs to reviewed branches and release tags.
3. Set the GitHub Actions secret `SIGNPATH_API_TOKEN` for a submitter and the variables `SIGNPATH_ORGANIZATION_ID`, `SIGNPATH_PROJECT_SLUG` and `SIGNPATH_SIGNING_POLICY_SLUG`.
4. For a review build, select the reviewed **branch** in Release Nuitka, leave `release_tag` empty and check `sign_windows`. Approve the request in SignPath after reviewing its source commit and product version. Verify the Windows artifact on a PC with Smart App Control enabled.
5. After a successful review, set the repository variable `SIGNPATH_ENABLED=true` to require this step for Windows releases. Launch release builds from the exact tag being built. Signing failures stop the Windows job before release upload. The standalone upstream libraries still need compatibility testing.
