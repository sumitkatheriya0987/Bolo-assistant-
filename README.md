# Bolo Assistant for Windows

Bolo handles Hindi, English and Hinglish commands for Windows apps, local files and WhatsApp drafts. Screen mode supports selected Notepad and practice windows.

## Quick start

1. Download the Windows ZIP from Releases and extract it into a writable folder.
2. Install 64-bit Python 3.10 with Tk and add Python to PATH.
3. Double-click Start Bolo.cmd. Try typing “Calculator kholo”.
4. For local speech, run Setup Offline.cmd once with internet access. It installs faster-whisper and downloads the multilingual model. Reopen Bolo and select Offline mic.

Cloud Live is optional and requires your own paid OpenAI API key. Never commit keys or personal files. Read the [full guide](Bolo/README.md) before enabling cloud speech or screen access.

## Testing and releases

From Command Prompt run `"Start Bolo.cmd" test`. This build requires Python and includes an unsigned Windows ScreenBridge helper with source. A version tag such as v1.0.0 triggers Windows tests and creates a draft GitHub Release with a ZIP. Review the draft before publishing.
