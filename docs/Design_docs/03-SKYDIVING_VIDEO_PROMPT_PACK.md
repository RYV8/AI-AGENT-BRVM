# Skydiving Emotional Video - Official Prompt Pack

Source brief: a 55-60 second vertical cinematic skydiving story about fear, hesitation, leap, freedom, and reflection. The tone must stay intimate, human, vulnerable, cinematic, and realistic.

Use the documented stack from `https://build.lewisnote.com/documentation`.
Do not place secrets in prompts. Inject auth headers in the client.

## Model Plan

| Step | Model | Endpoint | Job |
|---|---|---|---|
| 1 | `gpt-5.5` | `POST /v1/chat/completions` | Creative director and prompt architect |
| 2 | `gpt-image-2` | `POST /v1/images/generations` | Reference stills for continuity |
| 3 | `afri-voice-design` | `POST /v1/audio/afri-voice/design` | Intimate narration voice-over |
| 4 | `afri-music` | `POST /v1/audio/afri-music/generate` | Emotional score blocks |
| 5 | `elevenlabs-sfx` | `POST /v1/audio/sound-effects` | Cabin, wind, harness, landing SFX |
| 6 | `sora-2` | `POST /v1/videos/generations` | Final video clips |
| 7 | `audio-enhance` | `POST /v1/audio/enhance` | Clean and normalize stems |
| 8 | `gpt-5.4-mini` | `POST /v1/chat/completions` | Fast QC pass |

## 1) Master Prompt For `gpt-5.5`

```text
You are a senior cinematic producer and prompt architect.

Create a production-ready prompt package for a 55-60 second vertical skydiving film.

Story: a first-time skydiver faces fear, jumps anyway, and discovers a new relationship with fear.

Emotional arc:
Fear -> Hesitation -> Leap -> Freedom -> Reflection

The film must feel intimate, human, vulnerable, cinematic, and realistic.

Avoid exaggerated reactions, superhero energy, unrealistic camera movement, flashy transitions, and over-motivational tone.

Global settings:
- Aspect ratio: 9:16
- Duration: 55-60 seconds
- FPS: 24
- Before jump: cold tones, slightly desaturated, gray-blue atmosphere
- During freefall: neutral balanced colors, natural sunlight
- After parachute opens: warm golden tones, slight cinematic bloom

Deliver in this order:
1. creative thesis
2. character bible
3. 6-shot timeline with timestamps
4. exact Sora 2 prompts
5. reference image prompts
6. voice-over script
7. music prompts
8. sound design prompts
9. end text
10. edit rules
11. negative constraints

Keep the strongest emotional moment as the small smile during freefall.
Return concise, production-useful output only.
```

## 2) Reference Stills For `gpt-image-2`

Use one consistent character in every image: young adult, first-time skydiver, not overly confident, emotionally authentic, plain dark jumpsuit, tandem harness, realistic face, documentary realism, portrait 9:16, no text, no watermark.

```text
1. Inside a small aircraft before a jump, young adult skydiver looking at trembling hands, nervous breathing, soft daylight from the door, cold gray-blue grade, realistic skin texture, intimate documentary portrait.

2. Instructor tightening the harness on the same skydiver, fearful eyes, tight grip on a metal bar, open door in the background, wind entering the cabin, close emotional framing, photorealistic.

3. Close-up at the open aircraft door, hesitation and doubt, wind touching the face, tense jaw, believable body posture, cinematic realism, no glamour.

4. Freefall above clouds, the same skydiver beginning to smile with real relief and surprise, sunlight on the face, natural body movement, balanced color, ultra realistic.

5. Under parachute at golden hour, peaceful descent, relieved expression, quiet reflection looking back at the sky, warm cinematic bloom, realistic environment.
```

## 3) Voice-Over For `afri-voice-design`

```text
text: "I almost canceled this three times.

I kept telling myself... maybe next year.

Everyone else looked excited.
But all I could think was...

Why would anyone jump from a perfectly good plane?

Then suddenly...

There was no time left to think.

And somewhere between the fear and the sky,
I found a version of myself I had never met before.

I didn't leave fear behind that day.
I just learned I could move with it."

description: "Young adult voice, intimate, slightly nervous at first, natural breathing, restrained emotion, calm and reflective by the end, close-mic documentary tone, no announcer feel."

speed: 0.97
```

## 4) Music For `afri-music`

Follow the documented structure: genre + ambiance + instruments + tempo.

```text
0-20s
prompt: cinematic ambient, cold and intimate, low piano, atmospheric drone, sparse texture, 60 BPM
duration_ms: 20000

20-30s
prompt: cinematic tension, rising heartbeat percussion, muted piano pulse, restrained low-end pressure, 72 BPM
duration_ms: 10000

30-45s
prompt: cinematic orchestral, emotional opening, warm strings, piano, wide pads, hopeful lift, 84 BPM
duration_ms: 15000

45-60s
prompt: cinematic soft resolution, gentle piano, airy pads, warm sustained strings, calm emotional landing, 66 BPM
duration_ms: 15000
```

## 5) Sound Design For `elevenlabs-sfx`

Generate isolated stems so they can be layered in edit.

```text
1. small aircraft cabin vibration, distant engine hum, subtle metal rattle, quiet breathing
duration_seconds: 8

2. harness tightening, buckle clicks, fabric movement, nervous inhale
duration_seconds: 6

3. aircraft door opening, heavy wind pressure, interior air rush
duration_seconds: 5

4. freefall wind roar, overwhelming and raw, realistic, no music
duration_seconds: 8

5. parachute canopy opening, fabric snap, brief shudder, wind softening
duration_seconds: 4

6. soft landing on grass, relieved exhale, small laugh, fabric settling
duration_seconds: 5
```

## 6) Final Video For `sora-2`

Use 6 clips. Keep each clip short, realistic, and physically believable. Use matching `gpt-image-2` stills when possible.

Clip timing target: 56 seconds total.

```text
1. 8s, portrait 9:16, ultra realistic close-up inside a small aircraft before a jump, young adult first-time skydiver looking at trembling hands, nervous breathing, subtle plane vibration, natural daylight from the door, cold gray-blue grade, shallow depth of field, documentary style, restrained human emotion, slight handheld micro-shake, no exaggerated acting.

2. 8s, inside the aircraft, instructor tightening the harness, the skydiver forces a small smile, then looks down through the open door, wind entering the cabin, tight grip on a metal bar, intimate framing, natural motion, cold pre-jump tones, no hero look, no stylized action.

3. 8s, aircraft door fully open, intense wind, the skydiver hesitates at the threshold, then commits to the jump, real motion blur, brief natural camera instability, wind dominates, believable physics, documentary realism, no glamour.

4. 12s, the jump and immediate freefall, one second of wind-only impact right after leaving the aircraft, then stable fall above clouds, fear turning into shock, natural body movement, neutral daylight, cinematic but restrained, realistic aerial motion.

5. 12s, freefall above clouds, the skydiver shifts from fear to amazement, expression softens into a small authentic smile, arms open naturally, sunlight on the face, balanced colors, smooth aerial tracking, believable physics, documentary realism.

6. 8s, parachute opens smoothly, realistic jolt, then peaceful descent under warm golden sunlight, soft bloom, relieved laughter, looking up at the sky, warm emotional release, gentle camera movement, documentary style, soft landing.
```

## 7) Cleanup With `audio-enhance`

Apply this to narration and stems that need cleanup.

```text
url: <audio_url>
normalize: true
noise_reduce: true
```

## 8) QC Prompt For `gpt-5.4-mini`

```text
Review the final cut for realism, emotional restraint, timing, audio balance, color progression, and text placement.

Reject anything that feels too dramatic, synthetic, physically impossible, or overly motivational.

Return:
1. pass/fail
2. the 5 biggest issues if any
3. the smallest fix for each issue
```

## Edit Rules

- Use hard cuts, natural motion cuts, and audio-driven transitions.
- Avoid flashy transitions, glitch effects, and overuse of speed ramps.
- Keep shots short, usually 3-5 seconds when possible.
- Keep emotions restrained; the small smile during freefall is the key moment.
- Final on-screen text:

```text
FEAR DOESN'T ALWAYS DISAPPEAR
SOMETIMES YOU JUST GROW BIGGER THAN IT
```

