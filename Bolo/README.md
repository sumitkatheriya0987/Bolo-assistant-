# Bolo for Windows

Keep Start Bolo.cmd beside the Bolo folder. Double-click the launcher.
Requires Windows 11 and Python 3.10+ with Tcl/Tk and pythonw on PATH.
Basic chat needs no extra packages. Offline mic uses its own local environment. For visible startup
errors run python Bolo\bolo.pyw from the outputs directory.

## Offline voice and floating controls

Double-click Start Bolo.cmd. Choose **Offline mic** next to the text box.
The adjacent language menu offers Auto, Hindi, English and Hinglish. Try Hindi for mixed
Hindi and English or when Auto guesses the wrong language. Speak one command
after MIC ON, then pause for about a second. The mic closes before recognition.
A new click starts the next command. Click Stop or press Esc to discard a turn.

- “Open Calculator”
- “समय बताओ”
- “Notepad kholo”
- “कैमरा ओपन करो और फाइल एक्सप्लोरर ओपन करो”
- “WhatsApp pe Rahul ki chat kholo” after adding a saved name

Bolo displays the transcript and asks for confirmation before offline actions
that launch apps, change files or open links. Cancel if recognition is wrong.
Offline speech uses the local command parser even when Cloud AI is selected.
It gives text responses. It cannot answer general AI questions. Recognition
and interpretation need no API key or network. Online destinations such as
WhatsApp and Google still need internet when you approve opening them.

**Float** shows just the cloud on the primary display. Drag it to move. Click to show or collapse controls. Mic starts one offline command. Hinglish uses the Hindi recognition hint. Stop or collapse to cancel. Right-click the cloud to hide. Chat returns to the full
window. Hide cancels offline listening and minimizes Bolo to the taskbar.
Click its taskbar icon to restore. Stop cancels listening or local recognition.
The panel temporarily returns to chat for action confirmations. Finish Live
or Windows voice typing first. No Bolo microphone starts when you launch or
float the app. The separate Mic button uses Windows dictation or Cloud AI,
and Start Live is the paid online conversation mode.

Offline speech uses 16 kHz Windows microphone input, a loudness threshold and
a local multilingual Whisper small model via faster-whisper on the CPU.
Audio is passed in memory to a temporary process. No audio files are saved.
Speech must begin within about seven seconds. Turns are capped at about 18
seconds. Noise, quiet speech, accents, names and mixed languages affect results.
Bolo loads the model on the first request and keeps it in memory for two minutes
after the last result. The mic stays off between requests. Closing Bolo releases
the model. Language selection locks during each request and unlocks on Stop or completion.

### Repair or reinstall

Keep Bolo, Start Bolo.cmd and Setup Offline.cmd together. On another machine
install 64-bit Python 3.10 with Tk and PATH enabled. Run Setup Offline.cmd
with internet once and wait for the ready message. It builds offline_env,
installs faster-whisper from PyPI and downloads Systran/faster-whisper-small
from Hugging Face into model. Allow roughly 2 GB free for setup. No admin or
API key required. Reopen Bolo after setup. If a moved Python environment
fails, install into a fresh copy containing the source files and launcher
scripts without the old offline_env directory.


## Try it

Type a single command and press Enter. Example buttons fill the input for editing.
- Calculator kholo / कैलकुलेटर खोलो / open Calculator
- Notepad खोलो / Paint chalao / open files / open settings
- Downloads kholo / open Documents
- Google par Jaipur weather search karo / search for time zones
- YouTube par yoga / यूट्यूब पर योग खोजो
- Note: Buy milk / नोट लिखो गणित की किताब
- Copy Hello / कॉपी नमस्ते
- समय बताओ / date / help

Notes are new UTF-8 text files in Bolo\Notes. Keep this folder writable.
Downloads and Documents use standard home subfolders. Redirected folders may
not work. Opening an app reports the launch request, not whether its window appeared.

## Speech and privacy

Mic focuses the input and presses Win + H. Allow microphone access and enable
Windows online speech recognition if desired. Add Hindi and English keyboards
in Windows language settings and switch with Win + Space before dictating.
Stop dictation, check the transcript and press Enter. Windows may send audio
to Microsoft. Mixed Hindi and English accuracy varies with the selected language.
Ordinary chat and Mic dictation give text replies. Live is a separate opt-in mode.

Optional Cloud AI appears when OPENAI_API_KEY is set in the launching environment.
Keep keys private and out of project files. Enable the checkbox per session.
Mic then records up to 20 seconds via Windows MCI. Stop ends recording and
sends the WAV to OpenAI whisper-1 for transcription, replacing the input.
A temporary WAV is removed before upload under normal operation. Disable Cloud AI
before pressing Stop to discard. Unmatched typed or submitted commands go to
OpenAI gpt-4o-mini for intent classification. API usage may cost money.
Cloud features require internet, compatible audio hardware and model access.
If unavailable, turn off Cloud AI and use the examples.

Chat is kept in memory. Notes persist in plain text. Clipboard data may enter
Windows clipboard history or sync. Searches send the confirmed query to Google
or YouTube through your default browser. Avoid sensitive information.
Cloud suggestions, searches and clipboard replacements require confirmation.
Only fixed actions are dispatched. No shell commands, arbitrary paths, deletion,
screen reading or general desktop automation. Some punctuation and compound
commands are rejected. Local matching is rule-based and can misunderstand speech.

## Live conversation

The existing window keeps its old code. Open Start Bolo.cmd again after setup.
No additional Python packages are needed. Live requires internet and an OpenAI
API account with billing and model access. In Windows search for "Edit environment
variables for your account", create the user variable OPENAI_API_KEY with your
private key, then reopen the launcher from Explorer. Other programs running as
you may read this variable. Never share it or put it in project files.

Use headphones and a quiet room. Stop Windows dictation first. Click Start Live
once to authorize ongoing microphone capture and paid cloud processing. This is
independent of the Cloud AI checkbox for ordinary chat. The red MIC ON indicator
stays visible during replies. Speak, then pause for about a second.

- “Could you please open Calculator for me?”
- “क्या आप मेरे लिए पेंट खोल सकते हैं?”
- “Bolo zara Notepad khol do na.”
- “Can you explain why the sky looks blue?” Then ask “Hindi mein samjhao.”
- “YouTube par beginner yoga search karo.”

Speak over the AI-generated voice to cut playback and begin another turn.
“Ruko” or “बस” interrupts without ending Live. Say “stop live”, “live band karo”
or “लाइव बंद करो” to end after transcription. For immediate stop click Stop Live
or press Esc in the main window. Close any action dialog first. Voice processing
pauses during confirmation. Cancel to decline the action. All Live app launches,
searches, clipboard changes and notes require a click. The microphone stays open
while the dialog is visible but incoming frames are discarded. Closing Bolo also
ends Live. Already submitted requests cannot be recalled.

Windows captures the default input at 16 kHz mono. A local volume threshold
selects speech including a short lead-in and trailing silence. Noise or speakers
can trigger uploads, interrupt replies or cause feedback. Quiet speech can be
missed. Turns split at about 18 seconds. This is turn-based with continuous
listening. Network delays apply, including for voice stop. Commands use the same
restricted dispatcher as chat. Action acknowledgments may be in English.

OpenAI receives detected audio (whisper-1), unmatched prompts and up to four
recent Live exchanges (gpt-4o-mini), and reply text (gpt-4o-mini-tts). Avoid
private information. Replies use temporary WAV files removed after playback
under normal conditions. Live history resets on stop. Visible chat remains until
the window closes. API usage is billed separately for transcription, language
processing and speech. See https://openai.com/api/pricing/ before starting.
Without a key, use typed commands or Windows Mic dictation.

## Tests

From the outputs directory in Command Prompt run "Start Bolo.cmd" test.
Tests use temporary notes, a hidden Tk window and mocked application launches.


## Open Chrome or search in it

“Open Google Chrome”, “Chrome kholo” and “क्रोम खोलो” launch Chrome without
a search. “Chrome pe cats search kar do” asks for confirmation before searching.
If you omit the topic, repeat the full command with the desired search terms.

Reopen Start Bolo.cmd to load changes. In ordinary typed chat, no key is needed.

- क्रोम पर जाकर दिल्ली का मौसम सर्च करो
- Chrome pe jaake cats search karo
- open Chrome and search for cats
- search for C++ in Chrome

Review the topic and click OK to send it to Google in Chrome. Cancel skips the
launch. If asked for a missing topic, repeat the full request with the topic.
Bolo checks standard Windows Chrome install folders. For custom installations,
use “search for cats” to search in your default browser. Existing restrictions
on command separators and blocked terms still apply.

## Camera, File Explorer and WhatsApp

Open Start Bolo.cmd again to load the update. Typed chat needs no API key.
Windows Mic uses the same parser after you press Enter. Live transcribes speech
through OpenAI and uses the same checks. Speak digits clearly and always check
the number and text in the confirmation. Use typed chat for private drafts.

- “कैमरा ओपन करो और फाइल एक्सप्लोरर ओपन करो”
- “Camera kholo aur File Explorer kholo”
- “Open Camera and File Explorer”
- “फाइल एक्सप्लोरर ओपन करो” or “Open camera”

Camera requires confirmation and Windows Camera. Its preview may activate the
camera. Bolo never presses capture or records video. This exact pair is the only
exception to the one-action rule. Other combinations are unsupported.

### Create a new folder

- “Create folder Homework in Documents”
- “Downloads mein Photos folder banao”
- “डेस्कटॉप पर काम नाम का फोल्डर बनाओ”

Review the full path before accepting. Only one new folder directly under
Desktop, Documents or Downloads in your user profile is supported. Names are up
to 80 characters. No overwrite, rename, delete, move or nested paths. Redirected
or OneDrive folders may be unavailable. Check the actual path in the preview.

### WhatsApp drafts

- “Open WhatsApp” opens WhatsApp Web.
- “WhatsApp +12025550100: See you at six!” uses an example number.
- “WhatsApp pe 12025550100 ko message Namaste”
- “व्हाट्सएप पर 12025550100 को मैसेज नमस्ते”
- “WhatsApp choose: Hello!” opens WhatsApp’s recipient picker.

Replace the example with the actual international number including country code.
Use a colon before the message for best results. The supported range is 8 to 15
digits, with no leading zero. Bolo cannot verify who owns the number. For names
or an already open chat, use choose and explicitly select the chat in WhatsApp.
The picker may require additional steps. Bolo cannot read the current chat,
access contacts, simulate typing or press Send. Review the recipient and draft
inside WhatsApp before sending yourself.

Only after approval, the WhatsApp link passes the message and any number to
WhatsApp via the default browser. These can appear in browser history. Sign-in,
an active WhatsApp account and internet may be required. Messages are limited to
500 printable characters and existing command filters still apply. Cancel and
retype if speech recognition changes anything. See the official guide at
https://faq.whatsapp.com/5913398998672934/

## Open WhatsApp by saved name

1. Reopen Start Bolo.cmd. Click Contacts in the top bar with Live off.
2. For one person, enter their name and full phone number starting with + and
   the country code. Click Add and verify the number. To use both Rahul and
   राहुल, add each spelling with the same number.
3. For many people, use your phone Contacts app's Export or Share contacts
   function to save the contacts you want as a .vcf file. Transfer it privately
   to this PC. In Bolo click Contacts, then Import VCF and select that file.
   Standard UTF-8 vCards with FN or N and TEL are supported. Only names and
   phone numbers are stored. Check the import preview before accepting.
   Leave Local prefix empty for international + or 00 numbers. For local
   numbers that already omit trunk zeros, enter the calling code (e.g. +91)
   before importing. It is prepended to every unmarked number. Avoid this for
   mixed countries or numbers already containing an unmarked country code.
   Verify saved numbers using Filter by name. Remove selected removes only
   Bolo's copy. To correct a number, remove it and add the corrected entry.
4. Close Contacts. Type or say “WhatsApp pe Rahul ki chat kholo”, “Open chat
   with Rahul on WhatsApp” or “व्हाट्सएप पर राहुल की चैट खोलो”. Alternatively
   say “select WhatsApp contact”, then just “Rahul” on the next turn.
   Name-only input applies only after the prompt. Say cancel to exit it.
5. Matching ignores case and accepts complete leading words. Rahul can match
   Rahul Sharma. There is no fuzzy matching or automatic transliteration.
   If several phone numbers match, pick one. Check the full name and number
   and approve. For no match, retry with a saved spelling or cancel.
6. WhatsApp opens via https://wa.me/ and may ask you to continue or sign in.
   Type your own message there. For an optional draft, try “WhatsApp pe Rahul
   ko message Hello!” or “व्हाट्सएप पर राहुल को मैसेज नमस्ते”. Check both
   number and text. Only you press Send.

This list is independent of WhatsApp. It never reads your WhatsApp address book
or checks account membership. Imports are snapshots. Bolo saves a plain-text
copy in %LOCALAPPDATA%\Bolo\contacts.json. Protect that file and your export.
No imported address book is sent to AI. Typed supported contact lookups stay
local until you approve opening the link. The number and optional draft then
appear in a WhatsApp URL and may be in browser history. Windows dictation may
send speech to Microsoft. Live sends spoken audio including names to OpenAI
for transcription. For maximum privacy use typed commands with Cloud AI off.


## Open named files in Downloads

Reopen Start Bolo.cmd. Include Downloads and a filename in the same request.
Typed chat and Offline mic use the local parser without a key. Examples assume
you already have the corresponding file.

- “Open Project Report.pdf from Downloads”
- “Play Holiday in my Downloads folder”
- “Downloads mein Trip video chalao”
- “डाउनलोड में गणित पीडीएफ खोलो”
- “मेरे डाउनलोड फोल्डर में से छुट्टी वीडियो चलाओ”

A unique typed match opens immediately with the Windows default app. Mic
dictation submitted as text uses that same behavior. Offline mic and Live
show the exact filename for confirmation. Live still uses cloud transcription.
If several files match, Bolo lists up to six names locally. Repeat with the
exact filename and extension. If a name contains a type word such as “video”,
put the full filename in double quotes. Matching ignores letter case, and
when no extension is specified, spaces, underscores and hyphens are equivalent.
No partial-name guessing. “Open my Downloads folder” and “डाउनलोड फोल्डर खोलो” open the folder. Try “Downloads mein Trip video chala do” to play a named video.

Only regular files directly in the standard user profile Downloads folder
are considered. No subfolders, redirected folders, shortcuts, reparse points,
hard links, executables or macro-enabled Office formats. Supported extensions
are PDF, TXT, DOCX, XLSX, PPTX, ODT, ODS, ODP, MP4, M4V, MKV, WEBM, AVI,
MOV and WMV. Some punctuation and blocked command words are rejected. File
extensions cannot guarantee safe contents. Only open files you trust.



## Screen and local window control

Reopen Start Bolo.cmd. Keep the target visible and use a non-sensitive document.
Click Screen or say “window chuno” using Offline mic. Pick a Notepad window,
or choose Open a new Bolo practice window. Once the practice window appears,
click Screen again and select Bolo practice. The first number after the title is its
Windows process ID. Bolo never guesses which window you mean.

Use typed chat or Offline mic. Example commands:

- “read screen”, “screen padho”, “स्क्रीन दिखाओ” or “show buttons”
- “screen type Hello”, “field mein likho Namaste”, “फील्ड में लिखो नमस्ते”
- “scroll down”, “upar scroll karo”, “नीचे स्क्रॉल करो”
- “click Next”, “Previous par click karo” or “अगला दबाओ” in practice
- “disconnect window” clears the selection

Check the title, action and any proposed text before clicking OK. Cancel skips
the action. For multiple eligible editors choose one before confirming. Typing
fills an empty editor only, up to 400 printable characters. Clear it yourself
if you want another test. Practice navigation changes the page number.
Scrolling requires a supported editor with enough text to scroll. Notepad
support depends on its version and the controls Windows exposes. Select the
window again after title or document changes. Minimized, elevated or
unresponsive windows may be inaccessible. A check can take several seconds.

ScreenBridge.exe uses Windows UI Automation with a direct Windows edit-control
fallback. It checks the process, start time, window handle and title, control
identity and text preview again before acting. Only Next and Previous in the
practice window allow clicks. No arbitrary buttons, sending, saving, deleting,
screen capture, OCR, background monitoring or simulated keyboard input.
This feature cannot control other apps.

Bolo lists supported window titles locally and inspects the selected window
to find eligible controls. Read screen shows up to 30 accessible controls,
600 characters per editor and 2,500 characters of detail in local chat.
Password fields and some sensitive labels or content are excluded. Filters
cannot identify every secret. Avoid private windows. Chat previews remain
until Bolo closes. Bolo does not send screen data to AI. While connected,
use Offline mic instead of cloud Live or dictation. Cloud interpretation
of unmatched typed requests stays off until you disconnect. Close any
independent Windows dictation session yourself before using Screen.

### Screen on tabbed Notepad

Select a non-sensitive document before connecting and keep that tab selected
through confirmation. Bolo limits Notepad previews to the visible document
editor. It excludes tab labels and search fields. If no editor appears, try
Bolo practice. Notepad versions vary in their accessibility support.

Try “Could you please read the screen?”, “स्क्रीन पढ़कर दिखाओ”,
“neeche scroll kar do”, “ऊपर स्क्रॉल करें” or “type into the empty field Hello”.
If Windows times out, check the result before reconnecting and retrying.


Screen accepts speech punctuation. Try “Bolo, read my screen.”, “Screen, padho.”,
“नीचे स्क्रॉल करो ना।” or “Could you scroll up, please?”. For an empty field,
“Screen type: Hello, Ravi!” preserves the comma and exclamation point.
The picker and confirmation show the process ID followed by the window handle.
Choosing a new practice window clears any earlier target. Select the new
practice window before trying “Click on Next.”
