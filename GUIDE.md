# Voice Incubator guide

Everything the Voice Incubator app does, page by page. What it is and how to
install it are in the [README](README.md).

## The Voice Incubator integration

The integration (this repository's `custom_components/voice_incubator`) gives each
satellite:

- a **device** of its own, with its own area, made when the satellite
  connects to the app. A satellite that is also an
  ESPHome device appears twice: Home Assistant no longer merges devices across
  integrations. The new device starts in the ESPHome device's area, and has its
  own from then on. Deleted while its satellite is away, the device stays
  deleted until the satellite connects again.
- a **timer list** (`timer_list.<satellite>_timers`) holding its
  timers, and a **Timer ringing** switch
  (`switch.<satellite>_timer_ringing`) -- while it is in no area;

and each area a satellite is in a **timer list** every satellite there
shares (`timer_list.<area>_timers`, in the area), a **Timer ringing** switch
(`switch.<area>_timer_ringing`), as the Voice PE's own firmware has (see
[Timers](#timers)), a **do not disturb** switch
(`switch.<area>_do_not_disturb`; see [Do not disturb](#do-not-disturb)) and
a **night mode** switch (`switch.<area>_night_mode`; see
[Night mode](#night-mode)).

It streams an LLM conversation agent's answer to the app as it is made, and
speech to a satellite a sentence at a time (see
[Conversation agent](#conversation-agent)).

It also runs the commands' **intents** for the app, as Assist does (see
**Intents** below).

Without the integration the app still works, but satellites have no timers and
their areas are kept by the app; intents still run, through Home Assistant's
REST API, but can't tell an unavailable device apart.

### From Voice Labs

Voice Incubator was Voice Labs. Its integration is a new one
(`voice_incubator`, in place of `voice_labs`): install it from this repository
in the Marketplace, and the app sets it up the next time it connects. Then
delete the **Voice Labs** integration (Settings > Devices & services) and its
folder, `custom_components/voice_labs`. Until then the app keeps talking to the
old one.

In automations, the timer triggers are now `voice_incubator.timer_*`, and the
event each command fires is `voice_incubator_command` -- the app fires
`voice_labs_command` too, for now. Alarms and reminders stay on the
**Voice Labs** calendar while there is no **Voice Incubator** one.

## The Home, by area

The **Home** page lists **Whole Home** and then each area down the side,
grouped by floor (a select on a phone): the areas with a satellite, a device
or something of their own, and any you add (**Add area**, from Home
Assistant's). A dot beside each stands for each satellite there. Pick one for
its satellites' tiles and three tabs:

- **Commands**: Whole Home's are heard from every satellite, grouped by what
  they're for (your own first, under **Custom**, the skills last, under
  **Questions**), with the **Unknown command** at the bottom; type in the
  search box to find them by their title, description, example sentences or
  keywords. A sentence trigger shows its title, and a skill what it
  answers: open one for the rest. An area's are under its name, heard only from
  satellites there, then **Whole Home**: each of the whole home's commands
  and skills, and each group of them, with a switch to turn it off there. A satellite
  that hears one turned off in its area says "That command isn't available
  in the Kitchen." Where an area's own and the whole home's take the same
  sentence, the area's own goes first there: to have a command do something
  else in one area, duplicate it and make the copy that area's own. An
  area with no satellite has no Commands tab, unless it has its own.
- **Names**: an area's **Area Name** ("the lights in the kitchen") and its
  **Device Names**; Whole Home's every name heard everywhere, the devices in no area,
  the floors and the value lists (see [Names](#names)).
- **Settings**: Whole Home's are every setting of the app. An area may have
  its own of some -- its thermostat, shopping list and to-do list, the
  built-in voice, sounds and their instrument and pitch, silence to end,
  and **Response Level** (brief, or a beep: no command there says more; a
  question still answers) -- each the **Home Default** until **Change for
  the …**, and back with **Use Home Default**. Whole Home's Settings say which
  areas have their own. An area's **Music** player has no Home Default: see
  Music.

A satellite in an area has that area's commands and settings on top of Whole
Home's; one in no area has Whole Home's only (and "the lights" are none). An
area with a satellite has **Night mode** and **Do not disturb** at the top of
its page (see [Night mode](#night-mode) and [Do not disturb](#do-not-disturb)).

Satellites on the network are found and connected to automatically. As on
the stock Voice PE, a satellite's ring shows when it isn't connected: solid
warm white while it starts up and joins Wi-Fi, a blue sparkle until the app
connects to it, and a red sparkle whenever it has lost Wi-Fi or the app
(after 10 minutes of starting up, too). A satellite answers one app at a
time: to try one with another Voice Incubator app, disable its Voice Incubator device
in Home Assistant, and this app lets go of it until it's enabled again
(there, or **Enable** on its page). Click a satellite's tile for its page:

- **Settings**: its name, icon and area (with the integration, that is the
  area of its device in Home Assistant, and can be changed in either place),
  its music player, and how it listens and speaks. The area is what "the
  lights" means there, and which area's commands and settings it has. The
  floor comes from the area.
- **Test it**: type a sentence as if said there, listen to it live, and
  debug it.

The home's **weather entity**, **thermostat**, **shopping list** and
**to-do list** are in Whole Home's **Settings** (Home), and an area may have
its own thermostat and lists: the library's commands for them use these
unless one is given its own implied target (`home: weather`, `climate`,
`shopping_list` or `todo_list` on a command). With neither, the satellite
says "That isn't set up yet." (`not_set`). Where none is set, the app takes
Home Assistant's weather entity, its thermostat, and its to-do list called
"Shopping list" -- when it has just one of each; with several, you choose.
It does so once: clear or change one, and that stays.

### Wake words

Each satellite listens for the home's **preferred** wake word, or for up to
five of its own (three on older firmware). Both are picked on the **Wake
words** page, which is also where each wake word is tuned.

- **Okay Nabu, Hey Jarvis, Hey Mycroft** are built in. Every time the
  satellite thinks it heard one, the app checks again against **confusables**
  -- phrases that sound like it ("hey travis", "hey microsoft") -- so the
  satellite can listen eagerly and still hear you across the room.
- **Custom wake words**: a microWakeWord model (`.tflite`) and its manifest
  (`.json`), as ESPHome and the Tater Wake Words catalog share them. Upload
  both together on the Wake words page, or copy them into `wake_words/` in
  the app's configuration folder (`addon_configs/..._voice_incubator` over Samba).
  They run at the cutoff in their manifest -- the one they were trained for
  -- and are not checked a second time until you give them confusables. A
  model the satellite cannot run is refused when uploaded, and marked "can't
  run" when copied.

**Train** one of your own on the Wake words page (in English): type the
phrase ("hey computer") and the app makes the model. Piper says it 2,000
ways, in many voices, rooms and noise, and a model learns it against
speech, music and noise, starting from the base model the built-in words
come from. It takes about 20 minutes on a Raspberry Pi 5, every core of it
and about 2 GB of memory (a Pi without a fan slows down by a third or more),
and about 70 minutes on a Home Assistant Green; the app goes on answering
meanwhile, more slowly. The phrase field suggests what has been recorded on
the People page -- everyone's takes of a phrase, or one person's ("okay nabu
(Mike)") -- and a name of its own ("Okay Nabu (Mike)") keeps it apart from the
others of the same phrase; without one, it is called by its phrase. The new word is added as a
custom one, at a cutoff of 0.8 and not checked a second time. How well it
does can't be told before it is tried: try it from where people stand, tune
its cutoff, give it confusables, and train it again if it disappoints (two
trainings of the same phrase can differ). The first time, the page offers
to **Install** what training needs: TensorFlow and the **training kit** (the
speech, music and noise it trains against) -- about 1.2 GB to download on a
PC and 900 MB on a Raspberry Pi, and about 4 GB in the app's data, left out
of backups. **Remove** frees it again. A kit of your own in `wake_training/`
in the app's configuration folder is used instead of the downloaded one.

Open a wake word on the Wake words page to change:

- **Its cutoff** on the satellite: how sure the satellite's own model must be
  before it wakes. Lower hears it from further away, and fires more often on
  other speech: for a checked wake word the app refuses those, but the ring
  lights and the music ducks while it checks.
- **Its confusables.** Add a phrase people say near the satellite that wakes
  it by mistake ("okay nadine"); remove one that refuses the real wake word
  too. A word the checker doesn't know ("nabu") needs a pronunciation: the
  page guesses one, which you can correct, in the phones it lists. Built-in
  wake words can go back to their own list.
- **Its thresholds**: how close a confusable may come, how well each part of
  the wake word must fit, and when the speech model may overturn a refusal.
  They were measured for Okay Nabu on a Voice PE: change them a little at a
  time, and test from where people stand.

Saving rebuilds the wake word's checker, a few seconds on a Raspberry Pi;
**Restore its defaults** undoes everything changed. What you change is kept
in `wake_words.json`.

**Heard by several satellites.** The same wake word heard by more than one
satellite within a second is one person speaking, whatever their areas: the
satellite that heard it best answers -- the wake word furthest above the
background, on its echo-cancelled audio -- and the others flash their ring
dimly and stop. A satellite alone answers as quickly as ever. A session says
which answered ("answered by Kitchen VPE"), with how well each heard it.

### Listening and speaking

The app listens and speaks with models of its own, or with Home Assistant's
**speech-to-text** and **text-to-speech** entities: chosen for every satellite
in Settings, and under **Input** and **Output** on each satellite's
page.

With **Home Assistant Cloud** signed in, the app takes it the first time it
finds it: its speech-to-text, running **Always, as you speak** (below), and
its voice for the replies, for every satellite -- unless you had chosen one
already.
It does so once: choose another in Settings, or the app's own models, and
that stays.

- **Speech-to-text.** Commands are always matched on the satellite's audio
  first. The STT entity writes what the built-in TDT model would otherwise:
  example sentences said word for word, free text ("play …", timer names),
  and hints. It is only asked when one of those is needed, so "turn on the
  lights" never waits for it. Should it fail, or hear nothing, the built-in
  model stands in.
- **Runs.** **When needed** (the default): the command is sent to the
  speech-to-text entity after you finish speaking, and only when its words
  are needed. **Always, as you speak**: it hears every command while you say
  it, streamed from just after the wake word. Every session then has its
  transcript (in the list, and the Recognition step: what it heard, even
  when it wasn't needed), and one that is needed is ready as soon as the
  entity answers, with nothing left to send. Everything else is the same:
  commands are still matched on the audio first. Every command goes to the
  entity, which matters for a cloud one. For every satellite on the Settings
  page, or one satellite's own under Input. A session's Recognition step
  says what the entity did -- not asked, asked (what it heard, how long it
  took), heard as you spoke, or failed and the built-in model's words
  instead -- and the app's log has a line each time it answers.
- **Audio.** What the speech-to-text entity hears: **AGC** (the default), the
  microphone with automatic gain that commands are matched on; or **AEC**,
  echo-cancelled, with the satellite's own playback (its music, its voice)
  taken out. AEC is recorded about 25 dB quieter: send it as captured to an
  entity that levels its audio itself, or **AEC, boosted** (to a -3 dBFS
  peak) to one that doesn't. The same stretch of audio is sent either way,
  from where the wake word ended (as the wake word check placed it): the AEC
  capture runs 56.5 ms ahead of the AGC one, and is cut to match.
  Sound from other speakers, such as music on another player, is in both.
  For every satellite in Settings, or one satellite's own under
  Input; a session's Recognition step says which was sent.
- **Language.** Each entity is asked in the language you pick from the ones it
  supports, or automatically in its best match for the app's language.
- Without a speech-to-text entity, the app's own model (Parakeet) writes that
  text. It always hears AGC, so Runs and Audio show only once an entity is
  picked.
- **Text-to-speech.** Responses are spoken with the TTS entity (and the voice
  you pick) on the satellite's own media player -- Home Assistant sends it the
  audio's address and it plays it -- or, per satellite, on **another media
  player**. On its own player, the satellite finishes speaking before the
  call ends, and music turns down meanwhile. A command with nothing
  to say still plays its short sound on the satellite itself.
- **Built-in voice.** Without a text-to-speech entity, replies -- and
  announcements -- are said by Piper, in the voice picked in Settings:
  its language's own (Kristin in English) unless you pick another of Piper's
  voices in the app's language (US or British English, in English)
  (**Sample** plays the voice's recording first). A voice is downloaded the
  first time it is used, 60 to 140 MB; until then the one before speaks. For
  a voice trained on several people, pick the **speaker**. Piper's own
  settings are there too, each the voice's own when left empty: **length
  scale** (above 1 slower), **noise scale** (how much the voice varies),
  **noise W scale** (how much its rhythm varies) and **volume**. **Try** says a
  sentence in your browser with them before you save.

### Kaldi instead of Parakeet

**Commands heard by** (Settings, under Listening and speaking) is Parakeet,
or **Kaldi**: the speech model Speech-to-Phrase used, which some hear
better with. Kaldi hears only **example sentences** -- your commands' and
Home Assistant's sentence triggers' -- and **Kaldi sentences**, word for
word, with "um" before or "please" after. Keywords alone aren't heard: a
command with neither shows **not heard** on the Commands list, and says why
on its page.

- **Kaldi sentences** (on a command's page in Kaldi mode) have the slots
  they hear in braces: `turn on [the] {entity}`, `set the {area} lights to
  {percentage} percent`. Each is heard with every name on the Names page the
  command may take, every number, every value of its list. Each must be one
  way to say the command whole; one that reads as another command says so.
  The library's commands come with them, and yours go beside them. Parakeet
  doesn't use them.

- **Free text** is heard only from a **value list named as its slot**
  (Names, Value lists): with a list called `item`, "add milk to the shopping
  list" is also heard with every item of the list in place of "milk". A
  command or trigger that needs one shows **partly heard** or **not heard**.
- **Anything else** is refused: compared with a background of everyday
  words, a sentence that doesn't stand out isn't taken. "Sorry, I didn't
  understand that." -- or nothing, when no word was said at all.
- **Pronunciations** (a page of its own in Kaldi mode): how Kaldi says each
  word of your sentences. A word its dictionary lacks -- a name, "ecobee" --
  is guessed: check those first, and write your own in the model's phones
  (listed there, each with an example word). Saving builds Kaldi's
  sentences again, in a second or two.
- Questions for Home Assistant's agent, free text with no list, and the
  steps when nothing matches aren't heard. Home Assistant's voice
  assistants get the sentence heard, as written, or nothing.
- A session's Recognition step says what Kaldi heard, how far it was from
  the background, and what the background heard.

### End of speech

A satellite stops listening once you have started speaking and then gone
quiet long enough. **End of speech**, in Settings, sets how:

- **Detector**: **Silero VAD** (the default) judges 32 ms of audio at a
  time and notices the end of speech soonest. **microVAD**, microWakeWord's
  voice activity detector, judges 10 ms at a time and is smoother, but
  notices the end about half a second later, so give it a shorter silence;
  it says nothing for its first 0.76 s.
- **Speech at** (0.5) and **Silence below** (0.35): audio at least this
  likely to be speech is speech, and speech lasts until the likelihood falls
  below the second; in between, nothing changes.
- **Speech to start** (0.2 s): speech before the command has begun. Until
  then, silence ends nothing.
- **Silence to end** (the app's `silence_seconds` option, 1 s): silence
  after speech that ends the command. A satellite can have its own, under
  **Input** on its page (**Silence that ends a command**): a quick one in the
  kitchen, a patient one where people pause.
- **Speech to resume** (0.1 s): speech in a row that starts that silence
  over; a shorter sound (a cough, a click) only pauses it.
- **Longest command** (15 s, from the wake word): it stops listening then,
  whatever it heard.

A session's **End of speech** step says which detector ended it, and with
what. A session that reaches the longest command says why: the audio stopped
arriving, the wake word was still being checked, no speech was heard, or
speech never ended in enough silence.

## People

The **People** page lists who lives here: someone with things of their own,
an enrolled voice, or both. Add someone by name; their page sets:

- **Their own**: a to-do list, a calendar and a Music Assistant playlist.
  They are what "my" means when they speak: **Add to my to-do list** ("add
  call mom to my to-do list"), **Take off my to-do list**, **Check off my
  to-do list** ("check off fix the gate on my to-do list"), **Remind me**,
  **What's on my calendar** and **Play my playlist** act on the speaker's
  own. Where nobody has one of
  their own, those act on the command's own (the to-do list it was given);
  where someone does, the speaker must be known -- "Sorry, I don't know
  who's speaking." otherwise -- and someone without one gets the command's
  own. "The to-do list" and "the shopping list" are always the command's.
- **Replies**: the text-to-speech entity and voice replies to them are said
  in, in place of the satellite's.
- **Wake words**: wake words that are theirs, such as one trained on their
  recordings ("Okay Nabu (Mike)").
- **Voice**: enrolled on the People page, as below.

**Who is speaking**: the person their voice is recognized as; else the one
whose wake word started it; else, when the home has only one person, them --
unless their voice was heard and it wasn't theirs. With one person, no voice
is needed: enroll it to tell guests apart.
A session's Speaker step says who it was and how. To ask, add the library's
**Who am I** (People): "who am I", "who's speaking" or "what's my name" says
"You are Mike.", or "Sorry, I don't know who's speaking."

The library's "my" commands act on the speaker's own with `mine`
(`todo_list`, `calendar` or `playlist`): their to-do list or calendar
replaces its `slots.entity` (else the command's own, else the home's), their
playlist its `slots.query`. Its response
may say something of its own when nobody is known (`no_speaker`). The "my"
commands are in every language's library.

**Voices**: on the People page, pick a name and a satellite and read the
passage aloud in your normal voice, walking slowly around the room, for about
a minute; the ring blinks red while it listens. Enrolling again on another
satellite adds to the same voice. Each voice has a ring color, shown while
its commands are processed. Someone enrolled can also record a wake phrase
there, for training a wake word that hears them better.

## Commands

The Home page lists the commands as the library has them, a panel for each
group -- Climate, Covers and locks, Date and time, Lights and switches,
Lists, Music, People, Reminders and calendar, Satellites, Scenes and scripts,
Sensors, Timers and alarms, Weather -- with the ones you made from scratch
first, under **Custom**, and the skills last, under **Questions**. A command from the library
stays in its section when you change it, rename it or duplicate it. Each
language starts with the library's **What time is it**, **What's the
date** and **Never mind**, added the first time the app runs in it;
deleted, they stay deleted.

**Add**, on Whole Home's Commands or an area's, adds to that place: the
library's commands and skills -- search them, or show one group (the same
groups, and Questions) -- and, always at the top, a
custom command made from scratch. What the place already has is marked.
Related commands are shown together ("Thermostat", "Shopping list",
"Timers"): open one to see them. Most of the library's commands come in
**versions**, for what they act on; open one ("Play music") to pick:

- **in this satellite's area** -- nothing named: the satellite's own player
  (else its area's), or the lights in its area ("play jazz", "turn on the
  lights");
- **on a device by name** ("play jazz on the Mark 2", "turn on the desk
  lamp");
- **in an area or floor by name** ("play jazz in the kitchen", "turn on the
  lights upstairs").

Each version is a command of its own (`play_music_here`,
`play_music_device`, `play_music_place`): add the ones you want, and a
sentence goes to the one that takes what was said in it.

A command added from the library **follows it**, as an automation follows
its blueprint in Home Assistant: the library's changes reach it -- fixes,
better keywords.
Yours to set on its page: where it is heard, how much it says, the steps when
nothing matches, example sentences of your own (beside the library's), its
implied target, and its icon. The rest is shown, not changed: **Take
control** (at the top of its page) makes it yours to change all of it, and
the library's changes no longer reach it. Commands added from the library
before this version were made to follow it, with what you had set kept; the
file as it was is `commands.before-library.json`.

One you already have is marked **added**, and can be added again. Tick several to add them together; in a group,
**Select the … not added** ticks each command you have no version of (the
version for the satellite it's said to). A command has:

- **Icon**: to tell commands apart at a glance; by default, one for what it
  does (a timer, music, a script ...).

- **Description**: a verb phrase, "turn on the lights". It is also how a near
  miss is described: "It looks like you're trying to turn on the lights, but I
  didn't hear which room." Meaning and the model (When nothing matches) tell
  commands apart by it. Its id is made from it, and never shown.
- **Where**: Whole Home, an area's own, or nowhere (turned off). Whole
  Home's says which areas it is turned off in (on their Commands).
- **Listen for**:
  - **Example sentences**, said word for word. An example always matches when
    it is heard, ahead of keyword matches -- but only as all that was said:
    the example "pause" is not "pause the timer", which is the timer's.
    An example may be a template, as in Home Assistant's sentences: `(a|b)`
    is either, `[a]` may be left out, inside a word too --
    `(turn|switch) on the light[s]` is four sentences, each matched word for
    word. The editor shows what each template stands for. Examples have no
    placeholders (`{area}`): slots come from keywords. Each sentence costs a
    little on every call, so a template may stand for 512 at most.
    **Also sentences that mean the same**, under them, lets meaning run it
    when nothing else matched (When nothing matches).
  - **Keywords**: groups that must be heard (any one alternative of each), in
    any order, plus optional groups and words that must not be heard ("is",
    so "the door is locked" isn't "lock the door"). Write `turn ... on` for
    words that may be split: "turn the lights on".
  - **Names**: a device, a scene, a script, an area or a floor, from your
    names (see below), limited to some of them or (for devices) to some
    domains. A name may be shared by one in each room -- a scene called
    "cozy" in the living room and in the bedroom: it is the one in the room
    said ("make it cozy in the bedroom"), else in the satellite's area
    ("make it cozy").
  - **Number**: a preset (`percentage`, `temperature`, `duration`, `count`)
    or a range. A duration is heard as "ten minutes" or "an hour and a half"
    and arrives as `slots.duration` with `hours`, `minutes`, `seconds`,
    `total_seconds` and `text` (`HH:MM:SS`).
  - **Value lists**: "set the lights to red" gives `slots.color: red`. A
    value may be said several ways (`red: red, crimson`); lists can be shared.
    Every home has its language's own -- `colors` (red, orange, yellow, green,
    blue, purple, pink, white, turquoise, magenta), `color_temperatures`
    (English: warm white and the rest, in kelvin), `on_off`, `open_closed`,
    `locked_unlocked`, `cover_classes` and `hvac_modes` (heat, cool,
    heat_cool, auto, dry, fan_only, off) -- and editing one on the Names
    page makes it yours. One you don't want can be turned off there (a
    command that uses it can't be saved while it is). A Home Assistant
    sentence trigger's slot named as one (`start the {program} cycle`, with
    a list `program`) is heard from it too, as one of its phrases, and Home
    Assistant is sent the value: "start the economy cycle" as "start the
    eco cycle", for `trigger.slots.program` to be `eco`.
  - **Free text**, kept bounded so it can be heard reliably: between two
    keywords ("add … to the shopping list"), from a keyword to the end
    ("remind me to …"), or right before or after a keyword ("the … timer").
    It is spelled from the TDT transcript. **Also when the model hears its
    free text or values**, under it, lets the model run it when nothing else
    matched (When nothing matches); it is offered on a command with free text
    or a value list.
  - **A device in a room**: "turn on the fan in the office" picks the Fan
    that Home Assistant puts in the office -- names may repeat, one Fan per
    room. When none is there, nothing runs and the satellite says so ("…but
    there's no Fan in the Kitchen"). Without a room, a name several devices
    share is the one in the satellite's own room; with none there, nothing
    is guessed: "…but there's no Lamp here, only in the Office and in the
    Bedroom". A device set **Only from its room** (Names) is the same however
    few have its name. The room only picks the
    device out: Home Assistant is asked to turn on the fan, not the office.
    The library's device, cover, lock, brightness and thermostat commands
    take one.
  - **Rooms**: a room or floor you say must be one the command takes.
    "Pause the music upstairs" isn't pausing it here, and "what time is it in
    the kitchen" isn't the time: neither runs, and the satellite says
    "…but I can't pick a floor for it". A room inside free text is part of
    it ("play the kitchen sink"); at its end, it is where ("play jazz in the
    kitchen"). So is a device at its end ("play jazz on the Mark 2"): a
    command that takes that device runs, with "jazz" as the text, and one
    that can't take it doesn't swallow it.
  - **Ways to say it**: what is heard is never optional. Instead a command
    lists the combinations that may be said, each whole: "turn off the
    lights" with nothing named (the satellite's area), with an area, or with
    a floor. Without any, everything it listens for is said together. A
    command never runs with something you said left out: "turn off the
    lights in the bedroom" is the area combination, never the satellite's
    own area.
- **Implied target**: entities, areas or floors the command acts on without
  them being said. They reach Home Assistant as slots, as if they had been
  heard, so the phrase can be anything ("cooking mode") while the target
  stays fixed. A device, room or floor that is said takes the place of the
  implied one of its kind; a room said with an implied device, or one
  implied with a device said, only picks out which device.
- **What happens**: only respond, run a script, activate a scene -- a fixed
  one, or the one heard by name (`scene: heard`, `script: heard`, for a
  command listening for a scene or script name) -- run an
  action (Home Assistant script syntax), run an **intent** (below), a timer
  operation or a music operation (below), plus an
  optional **response** template that is spoken. Nothing to say plays a short
  sound. Or **nothing** at all: the library's **Never mind** ("never mind",
  "cancel", "forget it") only ends the conversation, silently. It also runs
  when it's the closest to what was said, and when not a word was heard
  after the wake word (most likely a false wake), rather than "Sorry, I
  didn't understand that."
- **How much it says** when it's done, one of five levels:
  0. **Silent**: nothing, not even a sound -- what a command that does
     nothing says by default. A question still answers.
  1. **Beep**: the acknowledgement sound (done). A question still answers.
  2. **Brief**: a fixed sentence, "Turned on the lights." -- the same every
     time, so text-to-speech caches it.
  3. **Specific**: what was heard, "Turned on the lights in the Kitchen.",
     "The 5 minute timer started."
  4. **Verbose**: everything it did, "Turned on Ceiling, Lamp and Strip in
     the Kitchen.", "The 5 minute timer started, finishing at 10:05 PM."

  A beep is for what you can see happen. A command set to beep that acted
  somewhere else -- another area, a floor, a device in no area -- says what
  the **Responses** panel in Settings says instead: the specific
  sentence unless you change it (Home Assistant's own says the brief one).
  The satellite's center button, pressed during a call, cancels it and what
  it is saying (the firmware's `voice_incubator.cancel`); so does **"stop"**, said
  alone while it says a reply. Pressed with nothing to stop or pause, the
  button starts a call: press to talk. Piper says a reply a
  sentence at a time, starting as soon as the first is ready, without the
  markdown a conversation agent writes (`**bold**`, bullets).

  The satellite has **sounds** of its own: two notes up the moment you stop
  speaking (it heard you, and is working on it); on up to finish the chord
  when it's done with nothing to say (the beep); down a minor third before
  it says it didn't understand, couldn't, or something went wrong; and up
  the chord as your conversation agent is asked. Each plays whole, and the
  reply follows it. In the same panel, pick the **instrument** they and the
  beep are played on -- any of the MuseScore General SoundFont's, by family,
  a grand piano unless you choose -- and the **pitch** they start from
  (each instrument has its own; a low one sounds better lower); **Try**
  plays them in your browser. Or turn them off.

  The done response can be written once, for every level, or once for each;
  a level without one says the closest written, less before more. Timers
  and music have built-in sentences for each level. Library commands come
  with theirs: lights, devices, scenes and music controls beep; timers,
  music to play, lists, the thermostat, covers and locks say what they did.
  Only "done" has levels: what went wrong is always said.
- **Responses by outcome**: what is said can depend on how it went. Every
  command has **done** (the response above) and **failed** (Home Assistant
  refused; "Sorry, that didn't work." unless you say otherwise). Timer
  commands have their own outcomes (below), and a script can pick one by
  returning `outcome`: `stop` with `response_variable` holding
  `{outcome: nobody_home}`. An outcome without a response of its own says the
  built-in sentence (a timer's, or the script's `speech`), never the done
  one.
- **Duplicate** (at the top of its page) makes a copy to change: to have a
  command do something else in one area, make the copy that area's own. The
  copy says the same example sentences and keywords; in that area the copy
  goes first, everywhere else the first.

A command that isn't heard in a satellite's area -- another area's own, or
the whole home's turned off there -- is not run there: it says "That command
isn't available in the Kitchen."

### Intents

A command can run one of Home Assistant's intents -- HassTurnOn, HassLightSet,
HassClimateSetTemperature … -- instead of an action, and the library's
commands for lights, the thermostat, covers and locks do. An intent runs on
what was heard: each device named (by its entity id), or the devices of its
kind added in Names to each area or floor named, else to the
satellite's area -- each part of its area, whether exposed to Assist
or not. An unavailable device is said, not counted as done. Its other slots are the command's
(`domain: light`, `brightness: "{{ slots.percentage }}"`: a template sees
the same variables as a response). `anywhere: true` means the whole home
when nothing of the kind is in the satellite's area ("open the garage door"
from the kitchen); `home: true`, the whole home whenever nothing is named
("lock up").

```yaml
intent:
  name: HassLightSet
  slots: {brightness: "{{ slots.percentage }}"}
```

Besides done and failed, an intent's outcomes say why it acted on nothing:

| outcome | when | says |
|---|---|---|
| `no_devices` | nothing of the kind added there | "There's nothing like that in the Kitchen." |
| `not_supported` | none of it can do what it needs | "Nothing in the Kitchen can change color." |
| `unavailable` | all unavailable | "Everything like that in the Kitchen is unavailable right now." |
| `no_area` | nothing named, and the satellite has no area | "I don't know which area I'm in. Give this satellite an area." |

When it acted on some, it is done on those: its response sees `result.count`,
`result.names` and `result.ids` (what it acted on), `result.unavailable`
(what it skipped) and `result.speech` (Home Assistant's own sentence, if
any). An **action** with `target: "{{ target }}"` reaches every device in the
area, exposed or not.

The library's questions answer the same way: "are any lights on in the
kitchen", "are the blinds open", "is everything locked" count the devices
added there in Names (their templates filter by `devices`), while
"is the desk lamp on" asks about the device named.

### What a device can do

Not every light changes color, not every cover can be set to a position, and
not every thermostat has a fan setting. A command says what its target must
be able to do with `supports` -- `brightness`, `color`, `color_temp`,
`position`, `tilt`, `temperature`, `fan_mode` or `hvac_mode` -- and the
library's do. For a setting from a value list, it also names the slot whose
value the device must have:

```yaml
supports: color               # or a list of them
supports: {fan_mode: mode}    # and have the mode said
```

Before it runs, the app checks the target against what Home Assistant says
each device can do (its supported features, color modes and modes):

- **A device named**, or the command's own or the home's: one that can't is
  left out, and with none left nothing runs: "Desk Lamp can't change color."
- **An area, a floor or the satellite's area**: only the devices there that
  can are acted on, each by name. With none that can, "Nothing in the
  Kitchen can change color." (`not_supported`, which a response can change).
- What was left out is said after the response at the **verbose** level
  ("Kitchen Ceiling can't change color."), unless the response uses
  `result.skipped` (their names) itself.
- A value said is the device's own as it writes it ("auto" is its "Auto"),
  else the one with all its words: "low" is "on_low" or "auto_low",
  whichever is more like what it is set to now -- "auto_low" from
  "auto_high". One it doesn't have: "HVAC can't set its fan to circulate."

A device the app knows nothing of is tried anyway, and Home Assistant
decides. The command's page warns when its implied target can't do what it
needs, and Settings when the home's thermostat (or another of the
home's things) can't.

### What Home Assistant gets

The action, the script and the response template all see:

| variable | |
|---|---|
| `slots` | what was heard plus the fixed target: `entity`, `area`, `floor` (lists of ids), the number (by preset name), value lists, free text |
| `satellite` | `id`, `name`, `area_id`, `area_name`, `floor_id`, `floor_name`, `device_id`, `timer_list`, `media_player` |
| `speaker` | who is speaking (People): `name` (or none), `score` (by their voice), `by` (`voice`, `wake_word`, `only_person`), and their own `todo_list`, `calendar` and `playlist` |
| `wake_word` | `id`, `name` and `phrase` of the wake word that started it (none each when typed) |
| `target` | `entity_id` from the slots (a room said with a device only picks it out), else `area_id`/`floor_id`, else the satellite's area: `target: "{{ target }}"` |
| `command` | `id`, `description`, `text` (what was heard) |
| `place` | where it acted: `said` ("in the Kitchen", "upstairs"; empty when unknown; by the rooms' names in Names), `here` (only the satellite's area), `areas` (ids; a floor's every area) |
| `names` | what each device is called when said: its name in Names, else Home Assistant's, by entity id -- every one named there, and the command's own: `{{ names[slots.entity[0]] }}`, or for another, `{{ names.get(e, state_attr(e, 'friendly_name')) }}` (not in the `voice_incubator_command` event) |
| `devices` | what is meant as part of an area: the devices added in Names and part of their area, each with its area there -- `devices.get(s.entity_id) in place.areas` (not in the `voice_incubator_command` event) |
| `result` | in the response only: what a script returned (`stop` with `response_variable`), plus `outcome`, `speech` (what would be said without your response) and, when it failed, `error` |

A script is called with these as its data, so its fields see them. What it
returns is a mapping -- Home Assistant refuses anything else, text included --
and its `speech` is spoken when the command has no response of its own, as
the library's Run a script has none; with no `speech`, the acknowledgement
sound plays:

```yaml
sequence:
  - variables:
      result: {speech: "Good night. Sleep well."}
  - stop: Done
    response_variable: result
```

Every command that runs also fires a `voice_incubator_command` event with the same
data plus `outcome` and `response` (what was said), failed ones included.

### Two commands at once

Two commands may be said together, joined by "and", "then" or "and then"
(in English; each language by its own words):

- two of them: "turn on the lights and turn off the TV", "lock the front
  door and then turn off the lights";
- one, on two things: "turn off the desk lamp and the floor lamp", "turn
  off the kitchen and bedroom lights", "turn off the lights and the TV";
- two, on one thing: "turn on the TV and set its volume to 50%" -- "it",
  "its", "them" and "their" are what the first acted on -- and "turn on the
  kitchen lights and set the brightness to 50", where the second names
  nothing: it's the kitchen's.

They run one after the other, and what both say is said as one sentence:
"Turned off the lights and the TV.", "Turned on the lights and turned off
the TV." Only when the whole sentence isn't one command, so "add apples and
bananas to the shopping list", "turn on the salt and pepper lamp" and "set a
timer for an hour and a half" are still one. Two at most. Both are done, or
neither: when one part isn't understood, nothing runs (it goes to the
conversation agent, if there is one, as a sentence nothing understood). A
command that asks first, as **Cancel every timer** does, is asked on its
own: "Ask me to cancel all the timers on its own."

## Timers

In an area with one satellite, Home Assistant can also offer its timer
tools to a conversation agent using the Assist API. A timer started that
way appears on the same list and rings the same satellite. If another
satellite joins the area, the list stays shared and the app's timer
commands still work. Assist needs a list on the calling device, so its
timer tools are unavailable for that shared list.

Add the commands from the library's **Timers and alarms** group. Timers belong to the
satellite that set them: "set a pizza timer for ten minutes", "how long is
left", "add two minutes to the pizza timer", "pause the timer", "cancel all
timers". A timer is picked out by:

- its **name**, recognized from the names of the timers that are running (the
  `running_timers` list, which the app keeps current), or else heard as free
  text and matched loosely ("lasaga" is the lasagna timer);
- its **length** when it was set: "the 5 minute timer";
- or it is the **only one**.

An **alarm** rings at a clock time: "set an alarm for seven thirty", "wake me
up at 6 am", "an alarm for half past six" (without am or pm, the next time it
comes round). It is an event on the app's calendar (see **Alarms and
reminders** below).

When several timers fit, the satellite asks which ("There's the pizza timer and
the 5 minute timer"). Timer commands say how it went, and each outcome can have
a response of your own (the editor shows what is said otherwise); templates
also see `timer` (the timer it was about) and `timers`:

| outcome | when |
|---|---|
| `done` | it was done (or, for "how long is left", said) |
| `no_timers` | nothing is running in the satellite's area (on a satellite in no area: on it) |
| `not_found` | the timer asked for, by name or length, isn't running |
| `ambiguous` | several fit; it asks which |
| `already` | pausing a paused timer, or resuming a running one |
| `missing_duration` | starting a timer or adding time with no length heard |
| `missing_time` | an alarm with no time heard |
| `failed` | Home Assistant refused, or the integration isn't set up |

Between calls the satellite's light ring shows the time left on each running
timer, in its own color: the whole ring is the longest timer's length, and
each timer's color reaches as far as it has left, the one finishing soonest
on top -- so where the colors change is when each finishes, the first one
next. Each keeps its color while it runs (the first in the LED Ring light's
color, so a timer alone looks as it always did), has at least an LED of its
own, and a paused one isn't shown; at night they are all amber. The ring
flashes while one rings. A finished timer **rings** on the satellite's
instrument, says which it was ("The pizza timer is done."), and rings on
until someone says **"stop"** -- the satellite listens for it while ringing
-- or "Okay Nabu" anything, or presses the center button, or 15 minutes
pass. Timers are held in memory by Home Assistant, so a restart loses them.

The area's **Timer ringing** switch in Home Assistant is on while a
satellite there rings (a timer, an alarm or a reminder) -- every satellite in
the area rings its timers alike. Turning it off stops the ringing, as "stop"
would, on every satellite ringing the same timers. Turning it on rings the
area's satellites as for a timer, with none to name: an automation can ring
them. A satellite in no area has its own, on its device.

### Alarms and reminders

Alarms and reminders with a time are events on a **Local
Calendar** in Home Assistant named **Voice Incubator**, which the app creates when
it connects (Home Assistant's Local Calendar integration, built in). They
outlive restarts, can be for another day or repeat, and show -- and can be
changed -- in Home Assistant's calendar. Add **Set an alarm**, **Cancel an
alarm** and **Say the alarms** from the **Timers and alarms** group, and
**Remind me**, **Cancel a reminder** and **Say the reminders** from
**Reminders and calendar**:

- "set an alarm for 7 pm tomorrow", "wake me up at half past six", "an alarm
  for every weekday at 6:45", "set an alarm tomorrow at 8", "an alarm in 20
  minutes";
- "cancel my alarm", "delete the 7 o'clock alarm" (without am or pm, either),
  "cancel my alarm for tomorrow";
- "cancel my reminder to call mom", "delete the reminder for tomorrow",
  "cancel the reminder at 5 pm": by what it is about (loosely: "call my
  mom" is "Call your mom"), its time or its day -- what is said after
  "reminder"; with one reminder, the only one;
- "remind me at 5 pm to call my mom", "remind me in 10 minutes to check the
  oven", "remind me to take the bins out every tuesday at 7 pm";
- "what alarms do I have", "what are my reminders".

Without am or pm, a time today is the next one to come round; on another day
an alarm is in the morning, and a reminder in the morning from 7 to 11, else
the afternoon. A reminder without a time ("remind me to buy milk") goes on the
to-do list among its entities (`todo.reminders` in the library's command),
calendar or not.

Alarms and reminders belong to the area, as its timers do: set on one
satellite, they are listed and cancelled from any satellite there. When one
starts, every satellite in the area rings: an alarm says the time and rings
like a timer, until "stop" (said on one, it stops on all); a reminder sounds
the alarm once and is said ("Reminder: call your mom."). A satellite in no
area has its own. An event added in Home Assistant is a reminder said on
every satellite. The description of each event the app adds marks it as an
alarm or a reminder and names the area (`[voice_incubator:alarm:<area>]`; one set
before alarms were the area's names its satellite, and is that satellite's
area's); keep that when editing one. One missed by
up to five minutes (the app was down) still goes off. The calendar is
followed live where Home Assistant can send its changes, else read every five
minutes. If the calendar can't be made, the Home page says why, alarms
are timers again, and a reminder with a time says so.

| outcome | when |
|---|---|
| `done` | set, cancelled, or (for the status commands) said |
| `listed` | a reminder without a time went on the to-do list |
| `missing_time` | an alarm without a time, or a reminder with a day but no time (or no to-do list) |
| `missing_reminder` | a reminder with a time but nothing to remind of |
| `no_alarms` / `no_reminders` | none set on this satellite |
| `not_found` | no alarm or reminder like the one asked for |
| `ambiguous` | several fit; it says them |

**Timers belong to the area.** Every satellite in an area shares the area's
timer list: a timer set on one is shown on each, asked about, paused or
cancelled from any of them, and when it finishes, each rings -- "stop" (or
the button, or "Okay Nabu") on any one stops them all. A satellite in no area
has a list of its own. Moving a satellite into an area loses the timers on
its own list.

The timer lists are Home Assistant's own (**Timer list** entities), so its
timers card shows them and can add, pause, cancel or remove a timer there.
Removing a timer that is ringing stops the ringing. Automations can follow
timers with Home Assistant's `timer_list.timer_created`, `timer_finished`,
`timer_paused`, `timer_unpaused`, `timer_time_changed` and `timer_cancelled`
triggers -- targeting an area's list, or the area -- and act on them with the
`timer_list.*` actions (`create_timer`, `cancel_timer`, `get_timers` ...).
Home Assistant's own Assist finds these timers too ("how long is left on the
pizza timer?" from your phone), by area.

Before Home Assistant 2026.12 had timer lists, the integration brought its
own: `voice_timer_list.*` entities, actions and the `voice_incubator.timer_*`
triggers. Updating the integration moves the lists to `timer_list.*` with the
same names and areas (`voice_timer_list.kitchen_timers` is now
`timer_list.kitchen_timers`). The `voice_incubator.timer_*` triggers still
work, on the old names too, until a later release: change automations to the
`timer_list.timer_*` ones, and `voice_timer_list.*` actions to `timer_list.*`.

## Music

Music plays on **Music Assistant**'s players. A satellite running a Sendspin
client (the Voice Incubator firmware does) shows up in Music Assistant by itself,
and the Voice Incubator integration finds that player from the satellite's MAC
address; the satellite's page shows it under **Music** and can pick another. Add the commands from the
library's **Music** group:

- "play Miles Davis", "play the album Kind of Blue", "play my chill
  playlist", "play So What by Miles Davis": Music Assistant is searched for
  what was heard and the closest match plays ("Playing Kind of Blue by Miles
  Davis."). "Add … to the queue", "play more like this".
- A genre: "play some jazz music", "play the jazz genre" (English). Music
  Assistant looks the genre up by name -- Home Assistant's search leaves
  genres out -- and one it doesn't have is searched for like anything else
  ("play chill music" may be the Chill playlist). "Play some jazz", without
  "music", is a search: the closest name wins.
- "pause", "resume", "stop the music", "next", "go back", "louder", "set the
  volume to 30 percent" (or "turn the TV up to 50"), "mute", "shuffle",
  "repeat", "what's playing".
- Pausing, skipping, the volume and muting work on **any media player**, not
  only Music Assistant's: with nothing named, whatever plays in the
  satellite's area -- its own music first, then another of Music Assistant's
  players added there (Names), then any other media player added there that
  plays, such as the TV. Say which when both play: "pause **the music**" is Music
  Assistant's players only, "turn **the TV** down" (or "the television") the
  media players whose device class is TV -- here, or in an area or floor
  named. A TV that only steps its volume is stepped, and asked for a level
  says so ("TV can't be set to a volume."). The words are the `media_kinds`
  list.
- **The satellite's own volume** (the **Satellites** group) -- what its dial sets: "turn yourself up",
  "speak up", "talk quieter", "set your volume to 40 percent", "turn yourself
  down to 20". Commands see
  its speaker as `satellite.device_media_player`.
- "move the music to the kitchen", "move the music upstairs", "send the music
  to the office speaker": what plays here -- the satellite's own player, else
  one in its area, else where it sent the music, else the one player playing
  anywhere -- moves there, queue
  and all, and stops where it was ("Moved the music to the Kitchen."). It
  goes to one player: on a floor with several, one that isn't already
  playing.

Each comes in versions: **in this satellite's area**, **on a different device**
("pause the music on the Mark 2", "play jazz on the Mark 2") and **in an area
or floor** ("play jazz in the kitchen", "turn it up upstairs"). Moving the
music has only the last two. Name the players, rooms and floors first (Names
page); a player must be a Music Assistant player.

The player is the satellite's own, unless a command names another (Target),
a room or a floor. Without one of its own, it is its area's **Music** player
(the area's Settings), else a Music Assistant player in the area: Home
Assistant's satellites (Home Assistant's voice assistants) have none the app
knows of, so an area's player is where "play jazz" plays from them -- a stock
Voice PE's own speaker, once Music Assistant has it as a player. The whole
home has none: a satellite in no area plays only where it's told. Pausing,
skipping, the volume and "what's playing" act on whichever player is playing
in the satellite's area when its own is not, and "resume" resumes what was
paused by voice. When nothing plays
there, they follow the music the satellite sent elsewhere -- "play jazz on the
Mark 2", "move the music to the kitchen" -- while it plays there (or, to
resume it or ask what it is, is paused there), and say where: "Volume at 40%
on Mark II Sendspin." "Play ..." always plays here. A player grouped with
others pauses and skips with its group.

Like timers, every music command has outcomes, each with a sentence you can
replace: `done` (controls play a short sound), `no_player`,
`nothing_playing`, `not_found`, `missing_query`, `missing_volume`, `already`
and `failed`. Templates also see `player` (the one it acted on: `entity_id`,
`name`, `state`, `title`, `artist`, `volume` ...), `players`, when it
searched `media` (`name`, `artist`, `media_type`, `uri`), and when it moved
the music `source` (the player it came from).

On the satellite, music is turned down while it listens to you or a timer
rings, never paused, and the center button pauses and resumes it.

## Lights

The library's **Lights and switches** group turns lights on and off and sets their
brightness and color, each in the satellite's area ("turn on the lights"),
in an area or floor named ("dim the lights upstairs"), or a light by name
("set the bed light to red"):

- **Brighter** and **Dimmer**: 30 percent at a time ("make the lights
  brighter", "turn the lights down", "dim the bed light", "brighter"),
  never down to off. In an area, only the lights that are on change, of
  those added there and able to dim; a light by name that is off comes
  on to be brightened. With none on, the satellite says so.
- **Set the brightness**: to a percentage, also turned on, up or down,
  brightened or dimmed to it ("set the lights to 50", "dim the lights to
  20", "turn on the kitchen lights to 50 percent").
- **Set the color temperature**: the white a light shines, by name -- warm
  white, soft white, neutral white, cool white, daylight ("set the lights to
  warm white"). They are the `color_temperatures` list, in kelvin (2700 to
  6500): change it in Names to name others.

Setting the brightness, the color
or the color temperature acts only on lights that can ("Kitchen Ceiling
can't change color."; see [What a device can do](#what-a-device-can-do)).

## Lists

The library's **Lists** group keeps a shopping list and a to-do list: the
home's (Settings), or the to-do list a command is given as its implied
target:

- **Add to the shopping list**: "add milk to the shopping list", "put eggs
  on the list". Several at once are items of their own: "add oranges and
  bananas" is two, "eggs, milk and bread" three (split at "and" and commas,
  in every language; "macaroni and cheese" is two as well, unless the list
  has one called that).
- **Check off the shopping list**: marks it done, and keeps it on the list
  as such -- "cross the milk off the shopping list", "check off eggs on the
  list", "mark bread as done on the list".
- **Take off the shopping list**: removes it -- "remove milk from the
  shopping list", "take eggs off the list".
- **What's on the shopping list**: says what is still to get -- "what's on
  the shopping list", "read me the shopping list", "what do we need from
  the store" -- the first five and how many more, with more than eight.
- **Add to the to-do list**, and **Add to my to-do list** (People).
- **Check off the to-do list** and **Take off the to-do list**: "check off
  call the plumber on the to-do list", "remove the dentist from the to do
  list".
- **What's on the to-do list**, and **What's on my to-do list** (People:
  the speaker's own, else the home's): what is still to do -- "what's on the
  to-do list", "read me my to-do list" -- as the shopping list's says it.

Checking off and removing take items that are on the list: what was heard
is matched to them as spoken, so "test three" is the item "Test 3", "the
milk" is "Milk", and a near spelling ("paper towel") is the closest. Several
at once are each one: "check apples and bananas off the shopping list",
"remove eggs milk and bread from the list" -- unless one item is called that
whole ("mac and cheese"). One that isn't on the list says so ("Bread isn't on
the list."), after doing the others. A command of your own sees them as
`items`, and its slot as them all, said ("Apples and Bananas"). Checking
off, removing and reading are in the English library for now.

Adding doesn't add what the list has already. Each item said is looked for
on the list by its words -- apart from emoji, case, "the", a number and the
plural, so "add two apples" finds "🍎 Apples", but "pears" isn't "peas":

- **Not on the list**: added.
- **Checked off**: checked back on, rather than added again. It is said as
  added ("Added milk to the shopping list."), and as put back when verbose.
- **On the list already**: left as it is, and said, after the others ("Added
  pears to the shopping list. Apples is already on the list.").

The to-do list's commands take what was said as one task ("call mom and
dad"); a done one is checked back on too. A command of your own does the same
with `adds_to_list` (`each` for several items at once): its sequence adds
`items` and checks `back` back on.

Emoji are never said: an item's ("🍎 Apples" is "Apples"), or a reply's.

## Weather

The library's **Weather** group answers from the home's weather entity --
set it on the **Settings** page, under Home -- with its daily forecast. A
command given its own implied target uses that one instead.

- **What's the weather**: now -- "It's partly cloudy and 15 degrees."
- **The weather on a day**: "what's the weather tomorrow", "what will be the
  weather tomorrow", "the forecast for Saturday", "the day after tomorrow",
  "this weekend" (both days) -- "Saturday looks cloudy, with a high of 18 and
  a low of 10, and a 20% chance of rain." With no day, today's: "what will the
  weather be like", "what's the forecast".
- **The weather this week**: "what's the forecast for the week", "for the
  next few days" -- "Mostly sunny, with highs from 15 to 21 degrees. Rain is
  likely on Thursday."
- **Will it rain**: "is it going to rain", "will it rain tomorrow", "will it
  snow on Saturday", "do I need an umbrella", "will it rain this weekend" --
  "Yes, there's an 80% chance of rain tomorrow." or "Probably not. Saturday
  looks cloudy, with a 20% chance of rain." Rain is likely at 50% or more,
  or when the forecast says rainy.

A day is today, tomorrow, the day after tomorrow, a day of the week (the
next one) or this weekend: the `forecast_days` list. The forecast is in
English for now.

## Climate

The library's **Climate** group (English) asks and sets the home's
thermostat -- set it on the **Settings** page, under Home -- or one a command
is given as its implied target:

- **Ask the thermostat**: "what's the thermostat set to", "what's the
  temperature inside", "how warm is it in the house" -- "It's 68 degrees
  inside. The thermostat is set to 70." (or the two it keeps between, in heat
  and cool mode).
- **Set the thermostat**: "set the thermostat to 70", "set the temperature
  to 70", "turn the heat up to 72" -- "Thermostat set to 70 degrees." In heat
  and cool mode the thermostat keeps two temperatures, and Home Assistant
  refuses one alone.
- **Turn up the heat** and **Turn down the heat**: "turn up the heat", "turn
  the thermostat down", "raise the temperature" -- a degree Celsius at a
  time, two in Fahrenheit, and in heat and cool mode both ends. "Turned the
  thermostat up to 70 degrees."; off, it says so.
- **Ask the thermostat's mode**: "what mode is the thermostat in", "what is
  the thermostat doing" -- "The thermostat is set to heat. It's heating now."
- **Set the thermostat's mode**: "set the thermostat to heat", "switch the
  thermostat to air conditioning", "turn off the thermostat". The modes are
  the `hvac_modes` list's: off, heat, cool, heat and cool, auto, dry, fan only.
  One the thermostat doesn't have is said: "HVAC can't be set to dry."
- **Ask the thermostat's fan**: "what's the fan mode" -- "The thermostat's
  fan is on auto.", "The thermostat's fan is on high."
- **Set the thermostat's fan**: "set the fan mode to auto", "turn the
  thermostat fan on", "set the thermostat fan mode to low". A fan alone is a
  fan's ("turn on the fan"). The modes are the `fan_modes` list's -- auto,
  on, off, low, medium, high, circulate, and both at once ("auto low", "on
  high"): Home Assistant's words for them, matched to the thermostat's own by
  their words. Where its modes are "on_low", "on_high", "auto_low" and
  "auto_high", "low" keeps the rest of what it is set to: "auto_low" from
  "auto_high", "on_low" from "on_high".

Set the thermostat is a version of **Set the temperature**; its other sets a
thermostat by name, through Home Assistant's intent.

## Covers and locks

The library's **Covers and locks** group opens and closes covers and locks and
unlocks locks, and answers "is the garage door open?", "are the blinds closed
in the bedroom?", "is the front door locked?" and "is everything locked?". The
**Lights and switches** group answers "are any lights on (upstairs)?".

- **By name** ("open the garage door", "lock the front door"): add a name for
  the cover or lock in Names. A binary sensor of the lock class can
  answer "is it locked" too (on means unlocked); type its entity id there.
- **By type** ("close the blinds", "open the garage door", "close all the
  curtains upstairs"): no names needed. The cover's device class says what it
  is; the area or floor you name, else the satellite's area, says which. When
  the satellite's area has none of that type, every one in the home is meant.
  When there are none, it says so.
- Unlocking works for anyone the satellite hears: put the command on the
  satellites that should have it, not the Home.

- **To a position** ("set the blinds to 50%", "lower the shades to 20
  percent", "set the garage door to 30%"): 100 is open, 0 closed. Only covers
  that can be set to a position are; the rest of that type there are left
  out, and with none that can, "The garage doors can't be set to a
  position."

Opening, closing, setting and "is it open" come in versions: by type in the
satellite's area ("open the blinds"), a cover by name ("open the skylight"),
and by type in an area or floor ("close the shades upstairs"). Locks are
only by name, and "lock up" and "is everything locked" are every lock.

## Sensors

The library's **Sensors** group (English) asks a sensor or a binary sensor by
the name you give it in Names:

- **What a sensor says**: "what's the outside temperature", "how much is the
  dryer power", "tell me the humidity" -- "Outside Temperature is 12.5
  degrees." Its value is said in its unit (degrees, percent, watts, kilowatt
  hours ...), its state in words otherwise ("Washer is rinse cycle.").
- **Is a binary sensor on**: "is the front door open", "is the basement wet",
  "is the office occupied" -- "No, Front Door is closed." It answers in the
  words of the sensor's device class (open or closed, wet or dry, occupied or
  clear, connected or disconnected ...): yes or no when asked about one of
  them, else what it is. The words it hears are the `binary_states` list.

Names may repeat, one in each room: "what's the temperature in the kitchen"
asks the kitchen's sensor named "temperature", and without a room, the
satellite's.

## Announcements and intercom

**Announce** and **Intercom**, in the library's **Satellites** group
(English), work between satellites:

- **Announce**: "announce dinner is ready", "tell everyone dinner is ready",
  "announce dinner is ready in the kitchen", "announce in the kitchen dinner
  is ready", "announce upstairs that it's bedtime". A chime, then the message, on every other satellite -- or those
  in the area or on the floor named. Their music is turned down meanwhile. A
  satellite in a call, ringing a timer or on the intercom says it once that is
  over, within a minute; a call started meanwhile cuts it off.
- **Intercom**: "connect to the kitchen", "call the bedroom voice assistant",
  "connect to the voice assistant in the office", "drop in on the office". This satellite says "Connecting to the Kitchen.",
  and once its call ends, both play a tone and what is said at each is heard
  at the other -- as a speakerphone does: the voice's band only, and while one
  side speaks, the other turned down, so the two can't squeal. Neither answers its wake words meanwhile, and both rings
  blink. The **button on either** ends it on both (another tone); so does
  either disconnecting, a timer finishing on either, or half an hour. Of
  several in the area named, it connects to the one that last answered
  someone -- where they likely are -- else the first by name, passing over
  one already in a call, ringing or on the intercom (busy) or on older
  firmware.

A command of your own can announce something fixed or a template of what was
heard (`announce: "Dinner is ready"`, `announce: "{{ slots.message }}"`), and
connect the intercom (`intercom: connect`, with an area to listen for). Both
need the satellites' firmware to be recent: the intercom says so when it
isn't. Announcements are said in each satellite's voice.

### Asking a question from an automation

The **`voice_incubator.ask_question`** action has a satellite chime, say a
question and listen for the reply with no wake word, as after the
conversation agent asks something back. What was said comes back as the
action's response, matched against the answers you give as Home Assistant's
own `assist_satellite.ask_question` matches them (each sentence is a
template: `[optional]`, `(a|b)`, and `{name}` for any words, returned in
`slots`):

```yaml
action: voice_incubator.ask_question
data:
  device_id: <the satellite's device>
  question: "The garage door is still open. Should I close it?"
  answers:
    - id: "yes"
      sentences: ["yes [please]", "sure", "close it"]
    - id: "no"
      sentences: ["no", "leave it"]
response_variable: answer
# answer: {"id": "yes", "sentence": "yes please", "slots": {}}
```

Nothing said, or nothing that matches, gives `id: null` (`sentence` is what
was heard, or empty). It waits, as an announcement does, for a call, a
ringing timer or the intercom there to end. `preannounce: false` skips the
chime; `timeout` (30 seconds) is how long to wait for a reply. It fails when
the app isn't connected, the satellite's area is on do not disturb, the
satellite is busy for over a minute, or a call starts on the satellite before
it listens (its button while it asks). Once it listens, everything said is the
answer, a wake word too. The device may be the satellite's own or its ESPHome
device. It needs the Voice Incubator firmware.

## Repeat that

**Repeat that**, in the library's **Satellites** group: "repeat that", "say
that again", "what did you say", "come again", "pardon". The satellite says
again what it said last -- an answer, an announcement, a timer -- or "I
haven't said anything yet." when it has said nothing since the app started.
It's heard said whole only: "repeat" alone is the music's **Repeat**. A
command of your own does it with `repeat: last`; its responses see
`result.said`.

## Do not disturb

Each area with a satellite has a **Do not disturb** switch: at the top of the
area's page, and in Home Assistant (`switch.bedroom_do_not_disturb`, in the
area) for automations -- on with a Schedule helper for bedtime, say. On, what
other areas send there is kept out:

- **Announcements** are said everywhere else, and the satellite that
  announced says so: "Announced it everywhere. Do not disturb is on in the
  Bedroom." With nowhere else to say it: "Do not disturb is on in the
  Bedroom."
- The **intercom** doesn't connect there.
- **Music** doesn't start, move there, resume, skip or get louder there.
  Pausing, stopping, turning it down and muting still work, from anywhere.

What is said in the area itself still works there: its satellite announces,
calls, plays music and answers as always, and its timers and alarms ring.

A command of your own keeps out too when ticked **Kept out of areas on do not
disturb** on its page (`do_not_disturb: true`), by the area or floor it acts
in; an announcement, call or music command unticked
(`do_not_disturb: false`) gets through. Kept out, it says "Do not disturb is
on in the Bedroom." unless it has its own response (`do_not_disturb`).

The switch comes with the first satellite in an area and goes with the last,
and keeps its state across restarts. It needs this integration up to date:
with an older one, nothing is kept out.

## Night mode

Each area with a satellite has a **Night mode** switch: at the top of the
area's page, and in Home Assistant (`switch.bedroom_night_mode`, in the area)
for automations -- on at bedtime with a Schedule helper or a sleep sensor,
or from a "good night" sentence trigger. On, light and sound are kept to a
minimum there:

- **A command that acts says nothing.** The ring shows how it went as the
  call ends: one slow green pulse when it was done, two quick red blinks
  when it wasn't, or nothing was understood. None of the sounds play.
- **What a blink can't tell is said quietly**, 15 dB down: an answer -- the
  time, the weather, the conversation agent's -- and a command's question
  before it acts ("Cancel all 3 timers?"), and the answer to it is heard as
  always. It is said with the built-in voice on the satellite, even where a
  Home Assistant TTS entity speaks by day.
- **The ring is dim and amber** while you speak and the command is worked
  on, and dark between calls (the LED Ring light aside); the timer
  countdown shows dimly. The satellite's own sounds (the mute switch, the
  headphone jack) don't play.
- **Nothing comes in from other areas**: night mode is do not disturb too.
- **Timers and alarms still ring** as loud and bright as ever, and say what
  rang. An alarm doesn't turn night mode off.

It needs this integration and the satellites' firmware up to date: with an
older integration there is no switch; older firmware hears the commands but
shows no blink and keeps its ring as by day.

## When nothing matches

In order, each only when the one before found nothing:

1. **The home's sentences**: what was said, heard as one of the sentences
   the commands say -- their words in any order, with their names and
   numbers, and their example sentences -- when one is close to what was
   heard. A session's Recognition step shows the sentence and its cost,
   taken or not. Free text and two commands together are never one of
   them: those go on below.
2. **Keywords and example sentences**: in the audio, then -- when nothing
   matched there -- in the transcript the speech model wrote (the built-in
   TDT, or your Home Assistant STT), so "unlock the front door" heard plainly
   by the speech model runs even when the keyword evidence in the audio was
   weak. A doubtful match in the audio -- one that left a word it heard as
   something else unexplained ("resume the chicken ..." as resuming the
   music), or was heard only poorly -- runs only when the transcript says the
   same command, surely; when it says another, that one runs, and when it
   says none, or is as unsure ("what day is Christmas" as What's the date),
   nothing does, and the steps below go on. A name counts for more than none: when the audio matched a
   command naming nothing, with a word left over, and the transcript names
   a device, area or floor for another version of it, that version runs
   ("set bed light to green"). A session's Recognition step says so. Typed text (a
   satellite's Test it) is read as said, word for word.
3. **Skills** (Questions, among Whole Home's commands): spelling,
   dates, the clock, units and arithmetic answer exactly ("what's twelve
   times eight").
4. **Meaning**, for the commands chosen for it (below).
5. **A small model**, for the commands chosen for it (below).
6. **The conversation agent** (Settings), when there is one.
7. **The Unknown command** (below) -- or **Never mind**, silently, when it
   is the closest to what was said, or when not a word was heard after the
   wake word (most likely a false wake).

Choose a command for meaning on its page with **Also sentences that mean the
same** (under its example sentences), and for the model with **Also when the
model hears its free text or values** (under its free text), or many at
once with **Choose commands** under "When nothing matches" on the
**Settings** page, where each step can also be turned off for every command
(a command's page then says "off in Settings", and a call's trace says why
the step was skipped). Commands from the library are not chosen until you
choose them.

Home Assistant's sentence triggers are under **Choose commands** too, and
on each one's page (open it from the Home page; **Edit in Home Assistant**
opens its automation). What
was said isn't one of a trigger's sentences, and Home Assistant would run
nothing for it, so it is sent one that is:

- **Meaning**, for a trigger with sentences of its own: "time to hit the
  hay" can run a "good night" trigger, sending the sentence closest to what
  was said.
- **The model**, for a trigger with free text (`play {album} by {artist}`):
  "put on Kind of Blue by Miles Davis" hears an album and an artist, and
  sends "play Kind of Blue by Miles Davis" -- only when Home Assistant would
  hear it as that trigger. The model knows the trigger by its automation's
  **description**, else its name: describe what it does, as for a command.
  Name the wildcards for what they hold (`{album}`, not `{x}`): the model
  looks for each by its name.

- **Meaning** picks the chosen command a sentence is very close to -- its
  example sentences and description: "kill the lights in the office" for
  "turn off the lights". Example sentences match far better: on the
  benchmark's sentences, the right command scored 0.86 against one of its
  examples, and 0.80 against its description, where meaning runs a command
  at 0.80. What was said in it -- the room, a number, a name --
  the model below hears, and that picks the way of saying it (the office, or
  nothing named: the satellite's area). A command that hears nothing runs at
  once. With the model turned off, meaning runs only commands that hear
  nothing.
- **A small model** picks one of its chosen commands, or "not a command",
  and fills in what it needs: "throw on my workout playlist", "take milk off
  the list", "give me ten minutes for the pasta", "have you got the time". It is
  GLiNER2.5 small, which comes with the app, and adds about a
  third of a second on a Raspberry Pi 5, however many commands are chosen.
  When it hears nothing in the sentence ("lights out", "how late is it"), its
  pick runs only if meaning puts the same command first, ahead of the
  everyday requests that are no command ("thank you"). When its pick takes
  none of what it heard, the likeliest chosen command that does takes its
  place: with both chosen, "I need cookies to be on the shopping list" is
  closest to What's on the shopping list, which takes no item, and is Add
  to the shopping list.
- A command's **versions** (in this satellite's area, a device by name, an
  area or floor by name) are one choice to both: what was said picks the
  version -- "lights out in the bedroom" is Turn off the lights in an area or
  floor, "lights out" the one for this satellite's area. So are any commands
  you describe the same way.
  It compares the chosen commands with others close in meaning, chosen or
  not, and picks the likeliest chosen one. It runs nothing when it is not
  sure of that one (**Threshold**, 0.3: lower runs more, and more by
  mistake), or when the sentence is not a command at all. Each command is
  scored on its own, so a sentence meant for another leaves the chosen ones
  unsure: to it, "give me ten minutes" is How long is left on a timer (0.82)
  far more than Start a timer (0.21).

  It only runs commands the satellite may run, and never
  with a name, value or number you didn't say. Commands are told apart by
  their descriptions, so describe what each does in full: "play an artist,
  album, song, playlist or genre", not "play music". A call's trace says what
  was picked, how sure it was, and why it was not run.

Both are on, and do nothing until a command is chosen for them. A call's trace
shows what each step tried.

### The Unknown command

When nothing understood a sentence -- no command, no skill, nothing above --
the satellite says the closest command ("It looks like you're trying to turn
on the lights, but I didn't hear which room."), or "Sorry, I didn't
understand that." The **Unknown command**, always at the top of the Commands
page, says something else instead: a Home Assistant template, such as

```
Sorry, I couldn't understand the sentence {{ transcript }}.
```

It sees `transcript` (what the speech model heard), `heard` (what the keyword
matcher heard), `hint` (the near miss, empty when nothing came close),
`closest` (that command's `id` and `description`), `response` (what it says
without the template), and `satellite`, `speaker` and `place` as a command's
response does. A template that renders to nothing says the default.
Something understood but impossible as said ("the fan in the office" where
there is none) still says why.

## Skills

Skills (under **Questions**, among Whole Home's commands, each with a
switch; an area can turn each off, and **Delete** on its page takes it off
the list until it's added again) answer questions no command takes, exactly
and at once, without an LLM. Each is
computed, never guessed -- a question a skill can't read whole is left to
the next step:

- **Spelling**: "how do you spell necessary".
- **Dates**: "what day is Christmas", "is 2028 a leap year", "how many days
  until Halloween", "is today Halloween", "is it Christmas tomorrow", "is
  today a holiday".
- **Time from now**: "what time will it be in 45 minutes", "how long until
  5 pm".
- **Unit conversions**: "how many cups in a quart", "100 Fahrenheit in
  Celsius", "5 miles in kilometers".
- **Math**: "what's twelve times eight", "15 percent of 80".

They read questions however they are written -- "What's 50°F in Celsius?",
"12 × 8", "¼ cup", "$80" -- as well as spoken. A question about now or here
-- the weather, news, scores, prices, what's open -- is no skill's: it goes
to the conversation agent, or else the Unknown command.

Every skill runs on every satellite to begin with. Its page sets where it
**runs on**: every satellite, some, or none (turned off).

A skill's page sets its **level** -- how much it says, as a command's does:

- **Brief**: the answer -- "96."
- **Specific** (the default): the answer as a sentence -- "It's 96."
- **Verbose**: the question said back with it -- "Twelve times eight is 96.",
  "There are 4 cups in a quart."

and, for any level, a **template** of your own: a Home Assistant template
seeing `answer` ("96"), `question`, `response` (the built-in sentence at
that level), `satellite` and `speaker`. It's the same wherever the skill is
added.

Its page has the skill's **settings** too, the same wherever it's added:

- **Unit conversions**: its units, by what they measure. Each has a name, a
  plural, other names ("mm"), and a size in its measure's base unit: a cup
  is 236.6 milliliters. A temperature scale is set by where water freezes
  and boils on it. Change a unit, take one out, or add your own ("nautical
  mile", 1852 meters). **Measures**, under Volume: US customary (the
  default) or imperial -- the UK fluid ounce, pint, quart and gallon, and the
  metric cup and spoons (250, 15 and 5 mL) UK recipes use. "An imperial
  pint" or "a US cup" in a question is that one, whichever is set. **Precision**:
  significant digits in an answer that isn't whole, 4 unless set ("8.047
  kilometers"); whole numbers are said in full.
- **Spelling**: words spelled your way. Asked to spell "color", it can say
  C, O, L, O, U, R; a name the speech-to-text writes differently; or a
  phrase, such as "my last name". Spaces, hyphens and apostrophes are said.
- **Dates**: its holidays, each with a name, other names, and when it is: a
  date ("December 25"), a weekday in a month ("fourth Thursday of November",
  "last Monday of May"), Easter or days from it ("2 days before Easter"), or
  a date with its year for one that happens once ("June 20 2027"). The
  built-in ones are US holidays; change them, take them out, or add your own
  ("my birthday").
- **Time from now**: a 12-hour ("4:45 PM") or 24-hour ("16:45") clock.
- **Math**: its precision, as Unit conversions'.

Built-in units and holidays you haven't changed follow updates to the app.
**Restore built-in** puts back all of them.

## Conversation agent

What no command, skill or step under "When nothing matches" took can go to a
Home Assistant conversation agent (Settings, "Conversation agent"): Home
Assistant's own, or an LLM's (OpenAI, Google, Ollama ...). Its answer is said,
and what it doesn't understand either is the Unknown command's.

Each area keeps a conversation with it -- every satellite there shares it;
one in no area has its own: for 5 minutes after its last answer there (a
setting, as the Voice PE's `conversation_timeout`), the next sentence
continues it, so "who wrote The Odyssey?" ... "when did he live?" follows on.
Home Assistant's chat log keeps the whole conversation under its id, as
Assist's does. Skills still answer first.

An LLM's answer is said as it comes: a sentence at a time, each said while the
agent is still writing the rest -- by Piper, or by a TTS entity (a TTS stream
played on the satellite; one that streams its input, such as Home Assistant
Cloud's or Wyoming Piper's, says each sentence as it comes). Home Assistant's
own agent answers at once. This needs this integration up to date; with an
older one the whole answer is said once it is done.

**Its voice** gives its answers a voice of their own, so you can tell them
from the commands': a built-in voice (and speaker), or a TTS entity and its
voice. By default they're said like everything else -- in the satellite's
voice, or the speaker's own (People).

A dry run (Test it without "Really run it", or a dry-run debug session)
never asks the agent, since it can act in your home.

## Home Assistant's voice assistants

The app is also a Wyoming service, so Home Assistant's own voice assistants
can use it: for satellites that aren't the app's (a Voice PE with Home
Assistant's firmware, a phone, a Wyoming satellite), and for what's typed in
Assist. Home Assistant finds it (**Settings > Devices & services**,
Discovered); once it is added, pick its speech-to-text, text-to-speech and
conversation agent for a voice assistant (**Settings > Voice assistants**),
all three or any of them.

- **Speech-to-text** hears as the app's satellites do: with the built-in
  model, or the speech-to-text chosen in Settings -- asked when its words are
  needed, or hearing every command as it is said ("Always, as you speak");
  the built-in model stands in when it fails. It writes what it heard as the
  command it heard. The speech model spells well but doesn't know your names
  ("Turn on the Neno leave"), while the command was heard with the name in
  the audio; so the names and numbers it was heard with are written over the
  words said there, as the Names page has them: "Turn on the Nanoleaf." That
  is given only when it reads back as the same command; else the words as
  heard, if they do; else the command's own words ("turn on Nanoleaf"). A
  chosen speech-to-text's words, when it heard them, are tried as they are
  first. What isn't a command is the words as heard. Sessions shows what was
  given, and how.
- **Text-to-speech** is Piper, with every voice it has (not only those
  downloaded): each is downloaded the first time it is used -- which takes a
  moment -- and removed once it has gone unused for 30 days, unless the app
  speaks with it. An LLM's answer is said a sentence at a time, as it comes.
- **The conversation agent** is your commands, skills, "When nothing
  matches" and conversation agent, as on one of the app's satellites in the
  asking satellite's area (its Home Assistant device's). When its
  speech-to-text gave the words a moment ago, it hears their audio again
  rather than the words, as the app hears its own satellites. A question it
  asks back -- a command's confirm, the agent's -- keeps the conversation
  going, and the satellite listens for the answer.

Some things are different on a satellite that isn't the app's:

- A command that would beep says its brief response instead: Home Assistant
  plays its sound only for its own agent.
- A timer is set by Home Assistant's own agent, on that satellite, which
  rings it. Alarms and reminders still ring on the app's satellites in its
  area.
- There's no night mode (it can't blink), and no call sounds.

Its speech-to-text is never the app's own: one called Voice Incubator would ask
itself, so Settings doesn't offer it, and one chosen before is passed over
for the built-in model.

Only Home Assistant may connect: from this machine, or the Supervisor's
network. The `wyoming_port` option moves it (0 turns it off).

## Names

What voice acts on, and what things are called when spoken, each pointing at
one Home Assistant id. Nothing is taken from Home Assistant automatically:
search for an entity, area or floor and its name, aliases and area are
offered as a starting point. Add the spellings the speech model actually uses
as aliases ("Echo Bee" for ecobee). Home Assistant's suggestion is its
entity's own name (else its friendly name), and its voice assistant aliases
-- not one that is the name again.

Names are on the Home page's **Names** tabs: an area's own names and its
devices on the area's, and on Whole Home's, every name heard everywhere (to
find one, and see which are shared), the devices in no area, the floors and
the value lists.

**Devices.** Voice acts only on the devices added -- Home Assistant's
exposure to Assist doesn't count -- each in its area: Home Assistant's,
unless you pick another for voice (one added on an area's Names goes there).
Searching to add one on an area's Names lists the area's devices first, then
those in no area, then the rest; before you type, only the area's that
aren't added yet (on Whole Home's, those in no area).
A device has two lists of names:

- **In its area**: heard from a satellite there ("the lamp" in the office).
  Also from other areas with the area said ("the lamp in the office"),
  unless you turn that off. No other device in the area may have one.
- **In the whole house**: heard from every satellite ("the office lamp"). No
  other device may have one.

Adding a device fills both from Home Assistant: its name without the area in
its area, and with the area in the whole house -- "Office Lamp" in the Office
is "Lamp" there and "Office Lamp" everywhere. Clear the whole house names and
it is heard only in its area; clear both and it has no name.

On a satellite in its area, its area's names go first: "the lamp" there is
that lamp, even if another device's whole house name is "Lamp". Heard where
it is no device's, or where two have it (Home Assistant moved a device into
an area with a name it has), nothing runs and the reply says why; Names
shows a name two devices share. When voice speaks of a device it uses
the name you'd use where you are: "the lamp" in the office, "the office lamp"
elsewhere.

A light, cover, valve, lock, door or window sensor, thermostat or media
player is also **part of its area**, unless you turn that off: "turn on the
lights" there is its lights added here, "close the blinds" its blinds,
"pause" what plays there, "is everything locked" every lock added, "is
anything open" every door and window. A night light not part of its area
stays as it is, and is still "the night light". Devices are limited to
lights, switches, fans, covers, locks, climate, media players, scenes,
scripts, input booleans, valves, vacuums, sensors and binary sensors; an
implied target may be any entity.


## Testing, sessions and debugging

- **Test it**, on a satellite's page, recognizes a sentence as if said there
  and heard word for word -- no speech recognition, so commands, skills and questions read
  exactly what you typed -- without running anything unless you ask. Tick
  "Say it first" to have the app's voice speak it and recognize the audio
  instead, to test speech recognition too.
- **Sessions** lists recent sessions -- everything from the wake word to the
  answer: what was heard, what it ran and what it said. A session's page
  puts that first, then its **steps** in order, each with its time since the
  session started and whether it succeeded: the wake word (with the
  probability the satellite's model came in with, against its cutoff; new
  voice_incubator firmware), its verification, the end of speech, the speaker,
  where the command starts, recognition, the action or answer, and what was
  said -- and how long it took: verification's decode, speaker
  identification, the acoustic model, recognition with the part TDT or the
  speech-to-text entity took, the action, a template, the conversation agent,
  and speaking (Piper's synthesis, or a text-to-speech entity's time until
  the satellite started saying it, and how long it spoke). Open a step for
  everything recorded about it -- every command that
  matched or was rejected and why, what was sent to Home Assistant -- and
  **Audio** for the waveforms.
- **Listen live** (a satellite's page, under Test it) plays what the satellite's
  microphone hears, as it hears it, and draws it: the level, the last few
  seconds, and what its voice activity and wake word models make of it --
  each one's probability against its cutoff, with a mark where a wake word
  was detected. The satellite streams only while you listen, its ring blinks
  red the whole time, and it doesn't answer a wake word meanwhile. It needs
  the voice_incubator firmware from this version.
- Tick **Keep every session** on the Sessions page to keep every session's audio,
  or debug one satellite (its page, under Test it). That keeps
  the satellite's audio and can be a **dry run**: nothing is executed, and
  you hear what would have been said. Kept sessions show their
  waveform with the wake word, the cut and the recognized words marked, and
  can be **replayed** through today's commands.
- **Who spoke**: a kept session's voice can be added to a person's -- one
  already known, or someone new -- from its Speaker step, so they are
  recognized better from then on (and their name reaches commands as
  `speaker`).

## What is kept

Everything the UI edits is in `/data`, as JSON the UI alone reads and writes:
`commands.json` (commands, names and value lists), `satellites.json`,
`settings.json`, `wake_words.json` and `people.json` (each person's own
things). They are not for editing by hand.
Files from before this version (`commands.yaml` and the others) are copied
to JSON once, and left as they were. The commands, written as YAML (the file
is JSON), look like this; each is edited on its page, and names and lists in
Names. One that follows the library is saved as `from` and what
you set (`from: lights/turn_on_here`, `verbosity: brief`).

```yaml
language: en  # what the commands are said in, unless one says its own
names:
  entities:
    climate.ecobee: {name: EcoBee, aliases: [Echo Bee, Thermostat]}
  areas:
    kitchen: {name: Kitchen}
lists:
  colors: {red: [red, crimson], blue: blue}  # yours: in place of the built-in colors
commands:
  ecobee_warmer:
    description: warm up the house
    slots: {entity: [climate.ecobee]}
    examples: [it's cold in here]
    require: [[warmer, warm up]]
    action:
      action: climate.set_temperature
      target: "{{ target }}"
      data: {temperature: 22}
    response: Warming up.
  lights_on:
    description: turn on the lights
    off: [nursery]  # the whole home's, but in these areas; area: office makes it an area's own
    require: [[turn on, turn ... on], [light, lights]]
    names: {area: {count: 1}, floor: {count: 1}}
    combinations: [[], [area], [floor]]  # nothing named: the satellite's area
    action: {action: light.turn_on, target: "{{ target }}"}
    verbosity: beep  # silent, beep, brief, specific or verbose (or 0 to 4)
    response:
      done:
        brief: Turned on the lights.
        specific: Turned on the lights {{ place.said }}.
  pause_timer:
    description: pause a timer
    require: [[pause], [timer]]
    lists: {timer_name: {list: running_timers}}
    combinations: [[], [timer_name]]
    timer: pause
    response:
      done: Paused.
      no_timers: There's nothing to pause.
      already: "{{ result.speech }} Say resume to start it again."
```

## Options

- `wake_cutoff`: the satellite detector's probability cutoff for the
  checked wake words (default: each its own -- 0.4 for Okay Nabu, 0.5 for Hey
  Jarvis, 0.7 for Hey Mycroft). Every detection of these is verified again
  here, so it can be generous. A cutoff set on the Wake words page wins.
- `speaker_threshold`: how closely a voice must match to be identified.
- `silence_seconds`: silence that ends a command. **Silence to end** in
  Settings -- the whole home's, an area's or a satellite's -- wins.
- `wyoming_port`: where Home Assistant's voice assistants reach the app
  (default 10800); 0 for nowhere.
- `debug_logging`: verbose logs.
