# Automatic posting to YouTube

The **Post to YouTube** workflow runs Mon, Wed and Fri at 17:00 UTC. Each run takes the next script in
`scripts/` (filename order) that is not yet listed in `posted.json`, renders it, uploads it as a YouTube
Short, and records it in `posted.json`. When every script is posted it does nothing until you add more.

To hold a script back, add `"skip": true` to it. To change the days or time, edit the `cron` line in
`.github/workflows/post.yml` (times are UTC). To post right now, open Actions > Post to YouTube > Run workflow.

Until the three secrets below exist, the workflow skips itself with a warning, so nothing posts by accident.

## One-time setup (about 20 minutes, all in the browser)

Never paste any of these values into a chat. They go only into Google and GitHub settings.

### 1. Google Cloud project
1. Go to https://console.cloud.google.com, sign in with the Google account that owns the AirDocter channel,
   and create a project named `AirDocter`.
2. APIs & Services > Library > search **YouTube Data API v3** > Enable.

### 2. OAuth consent screen
1. Open **Google Auth Platform** (or APIs & Services > OAuth consent screen) > Get started.
2. App name `AirDocter uploader`, your email for support and contact, audience **External**.
3. Under **Audience**, click **Publish app** so it is "In production". This matters: in "Testing" mode the
   login expires after 7 days and posting would stop. You do not need Google's app verification for
   your own account; you will just see an "unverified app" warning once, which you can click through.

### 3. OAuth client
1. **Clients** > Create client > type **Web application**.
2. Under Authorized redirect URIs add `https://developers.google.com/oauthplayground`.
3. Create, and keep the Client ID and Client secret open in that tab.

### 4. Get the refresh token
1. Open https://developers.google.com/oauthplayground
2. Click the gear (top right) > tick **Use your own OAuth credentials** > paste the Client ID and secret.
3. In the box under Step 1, type `https://www.googleapis.com/auth/youtube.upload` > **Authorize APIs**.
4. Sign in with the channel's account (pick the AirDocter channel if asked). On the "Google hasn't
   verified this app" screen choose Advanced > Go to AirDocter uploader > Continue.
5. Step 2 > **Exchange authorization code for tokens**. Copy the **Refresh token**.

### 5. GitHub secrets
Repo > Settings > Secrets and variables > Actions > New repository secret. Add three:

| Name | Value |
|---|---|
| `YT_CLIENT_ID` | Client ID from step 3 |
| `YT_CLIENT_SECRET` | Client secret from step 3 |
| `YT_REFRESH_TOKEN` | Refresh token from step 4 |

Optional: under the **Variables** tab, `YT_PRIVACY` = `unlisted` or `private` changes how videos are posted
(default `public`).

### 6. YouTube API audit (needed for public videos)
YouTube locks every video uploaded through the API as **private** until the Google Cloud project passes a
YouTube API compliance audit. Apply once, free, at https://support.google.com/youtube/contact/yt_api_form
("I would like to request an API audit"). Describe it as: a private uploader that posts the owner's own
animated educational shorts to the owner's own channel, no other users. Approval can take a few weeks.

Until it is approved, either wait to add the GitHub secrets, or upload the first videos by hand in
YouTube Studio (it can schedule them) and add their ids to `posted.json` so the bot skips them.

## posted.json
    {"youtube": [{"id": "01-closing-vents", "video_id": "abc123", "posted_at": "2026-12-14T17:00:00Z"}]}
Delete an entry to have that script posted again.

## TikTok
TikTok's posting API also keeps posts private until an app audit, and that audit expects a public app with
a website, so it is not worth it for one channel. Post TikToks from the rendered files with TikTok's own
scheduler (TikTok Studio on desktop), a batch at a time.
