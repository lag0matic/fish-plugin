# Fish Audio S3 Pro for COVAS:Next

> **AI-assisted project:** This plugin was developed with AI coding assistance. Expect bugs, rough edges, and unexpected behaviour. It is a community project, not an official COVAS:Next feature. Bug reports and constructive feedback are welcome.

An optional English TTS provider using the **paid** Fish Audio S3 Pro API in
low-latency mode. It streams 24 kHz PCM with a gentle high-end filter, adjustable
output gain (default -7 dB), and a short silent lead-in (default 200 ms).
No changes to COVAS or Elite Dangerous, and no extra Python packages.

## Setup

1. Use a COVAS:Next build that supports plugin TTS providers. Close COVAS and
   extract the plugin ZIP from [Releases](https://github.com/lag0matic/fish-plugin/releases)
   into its profile's plugins folder. On Windows the usual
   location is `%APPDATA%\com.covas-next.ui\plugins`. Confirm that
   `plugins\FishTTSPlugin\manifest.json` exists, with no extra nested folder.
2. Select **Fish Audio S3 Pro (paid, low latency)** as your TTS provider.
   In its provider settings, enter your **Fish Audio API Key** and **Fish voice ID**.
   Leave gain and lead-in at their defaults as a starting point. This provider
   does not fall back to the free Fish model.
3. Optional: paste [FISH_PROMPT.md](FISH_PROMPT.md) into a Fish-specific
   character prompt. Replace any conflicting delivery and cue instructions.
   The plugin does not edit prompts automatically.

The key is masked on screen and saved in your local COVAS configuration.
Do not share that configuration. If you prefer an environment variable, leave
the field blank and use `FISH_API_KEY` as before.

On stock COVAS, expressive tags can still appear in chat or overlay text.
That does not prevent Fish from performing them. To switch back, select your
previous TTS provider and restore that provider's character prompt.

Please report reproducible bugs without including keys, private voice IDs, or
personal logs.
