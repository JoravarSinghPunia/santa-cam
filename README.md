<div align="center">

# 🎅 Santa Cam

**Snap your fingers in a video call and Santa comes to get you.**

His sleigh flies round your head, he lands beside you and salutes.
Salute back and you both turn to snow, then your camera cuts to static and this:

<img src="docs/end-screen.png" alt="End screen: This colleague is currently in the North Pole" width="720">

Works with Microsoft Teams, Zoom, Google Meet and anything else that lets you pick a camera.

</div>

---

## Contents

- [What happens](#what-happens)
- [What you need](#what-you-need)
- [Install](#install)
- [Before you film](#before-you-film)
- [Gestures](#gestures)
- [Controls](#controls)
- [Using it in Teams, Zoom or Meet](#using-it-in-teams-zoom-or-meet)
- [Troubleshooting](#troubleshooting)
- [How it works](#how-it-works)
- [Credits and licence](#credits-and-licence)

## What happens

| | You do | On camera |
|---|---|---|
| 1 | **Snap your fingers** | A sparkle pops at your hand, sleigh bells start |
| 2 | Watch | Santa's sleigh and reindeer fly **behind your head, then in front of you** |
| 3 | Watch | Santa drops in on the opposite side to your hand and salutes |
| 4 | **Salute him back** | You and Santa dissolve into pixel snow |
| 5 | Sit tight | A Santa hat falls onto your empty chair |
| 6 | Enjoy | The feed tears into TV static and the North Pole end screen appears |

Prefer a cruel ending? Press **E** and Santa leaves without you.

## What you need

- **A Mac** (Apple Silicon or Intel). That's what it's built and tested on. The code is plain Python, so Windows or Linux may work with small changes.
- **A webcam**: a USB webcam or the laptop's own. iPhones and other virtual cameras are ignored on purpose.
- **[OBS Studio](https://obsproject.com)** 30 or newer. Santa Cam doesn't use OBS itself, only the virtual camera it installs.
- **Python 3** from [python.org](https://www.python.org/downloads/) if `python3` isn't already on your Mac. The installer fetches its own Python 3.11 for everything else.

## Install

**1. Get the code**

```bash
git clone https://github.com/joravarsinghpunia/santa-cam.git
cd santa-cam
```

Or click **Code → Download ZIP** on this page and unzip it.

**2. Turn on the OBS virtual camera (once)**

1. Open OBS and click **Start Virtual Camera**.
2. If macOS asks, allow the camera extension. It's in **System Settings → General → Login Items & Extensions → Camera Extensions**, or on newer macOS **Privacy & Security → Extensions → OBS → Media Extension**.
3. Click **Stop Virtual Camera** and quit OBS with **Cmd+Q**. OBS must stay closed while Santa Cam runs.

**3. Run it**

```bash
bash run.command
```

The first run takes a few minutes: it installs everything into a private `.env` folder and downloads the cut-out model (15 MB). After that it starts in seconds. Allow camera access for Terminal when macOS asks, then run it again if the picture is black.

## Before you film

Santa Cam swaps you for a photo of your empty room when you vanish, so it needs to take that photo first.

1. **Fix the webcam in place.** Lights on, chair where it will be.
2. **Click the "Santa cam controls" window and press B.** Get right out of shot. There's no timer: it waits until it can't see you, then beeps.
3. **Sit down and click the top of your chair** in the controls window. A red cross marks where the hat will land.

Press **B** again whenever you move the camera or the light changes. The controls window tells you when it thinks you should.

## Gestures

| Gesture | How |
|---|---|
| 🫰 **Snap** (calls Santa) | Hold your whole hand up in shot. Press thumb and middle finger together until the controls window says **snap armed**, then snap |
| 🫡 **Salute** (vanish) | Flat hand, fingertips at your temple. Hold it until you start to dissolve. Only works once Santa has landed and saluted |

If a gesture won't register, **Space** does the next step for you.

## Controls

Click the **Santa cam controls** window first. Nothing in that window is sent to your call.

| Key | Does |
|---|---|
| `Space` | Next step: call Santa, vanish, start again |
| `R` | Reset for another take |
| `B` | Photograph the empty room |
| Click | Set where the hat lands (top of your chair) |
| `E` | Switch ending: you both vanish, or Santa leaves without you |
| `C` | Swap between USB camera and laptop webcam |
| `M` | Mirror the picture sent to the call |
| `T` | Flip the end screen, if its text reads backwards in your preview |
| `F` | Full-screen stand-in meeting page, if you can't use a real call |
| `Q` | Quit |

Options: `bash run.command --no-sound` turns off the sound effects, `--no-virtual` skips the virtual camera.

## Using it in Teams, Zoom or Meet

1. Quit OBS (**Cmd+Q**), then start Santa Cam. The controls window should show **Virtual camera: ON** in green.
2. Restart Teams (or Zoom, or your browser for Meet) so it sees the camera.
3. On the join screen, pick **OBS Virtual Camera** as your camera and turn **off** background blur or effects.

You should see yourself with snow falling. You don't have to join a call: the pre-join preview is all you need to film.

> Teams mirrors your own preview, so Santa Cam flips the end screen to read correctly there. Everyone else in the call would see it backwards. Press **T** to flip it if you're showing it in a real meeting.

## Troubleshooting

| Problem | Fix |
|---|---|
| **Virtual camera: OFF** / "OBS Virtual Camera is not installed" | Quit OBS completely, then run Santa Cam again. If it still fails, start and stop the virtual camera in OBS once more, approve the extension in System Settings, and restart your Mac |
| Teams shows an OBS logo, black bars or no snow | OBS was open, or Teams is on your normal webcam. Quit OBS, restart Santa Cam, restart Teams, pick **OBS Virtual Camera** |
| Black picture | The camera is covered, or Terminal isn't allowed to use it: **System Settings → Privacy & Security → Camera** |
| You freeze instead of vanishing | The empty-room photo is out of date. Press **B** and leave the frame again |
| The hat floats in mid-air | Click the top of your chair in the controls window |
| The snap doesn't trigger | Keep your whole hand in shot, facing the camera, and wait for **snap armed** before snapping. Or press **Space** |
| Low frame rate | Close other apps. On slower Macs it switches to a lighter cut-out automatically |

## How it works

```mermaid
flowchart LR
    cam[Webcam] --> fit[Crop to 1280x720]
    fit --> matte[Robust Video Matting<br/>cut-out of you]
    fit --> mp[MediaPipe<br/>hands + face]
    mp --> g[Snap and salute<br/>detectors]
    g --> show[Show timeline]
    matte --> show
    room[Empty-room photo] --> show
    show --> obs[OBS Virtual Camera]
    obs --> call[Teams / Zoom / Meet]
```

- **Cut-out:** [Robust Video Matting](https://github.com/PeterL1n/RobustVideoMatting) runs on every frame. That's how the sleigh passes behind your head and how you dissolve away.
- **Gestures:** [MediaPipe Hands](https://developers.google.com/mediapipe) gives 21 points per hand. A snap is the thumb and middle finger touching, then the middle finger whipping into the palm. A salute is a flat hand with its fingertips at your temple.
- **Vanishing:** the frame you salute on is broken into about 11,000 pixel "snowflakes", coloured from your actual picture. The empty-room photo shows through where you were.
- **Art:** every sprite (Santa, reindeer, sleigh, hat) is drawn pixel by pixel in [`sprites.py`](sprites.py). No image files.

| File | What's in it |
|---|---|
| `santa_cam.py` | Camera, windows, keys and the main loop |
| `show.py` | The whole animation timeline: sleigh path, Santa, vanish, hat, TV static, end screen |
| `gestures.py` | Snap and salute detectors |
| `sprites.py` | The pixel-art cast |
| `cameras.py` | Picks a real webcam and skips iPhones and virtual cameras |

## Credits and licence

Built by Joravar. Code released under the [MIT licence](LICENSE).

It stands on:

- [Robust Video Matting](https://github.com/PeterL1n/RobustVideoMatting) by Peter Lin et al., GPL-3.0. The model is downloaded on first run and isn't included in this repository.
- [MediaPipe](https://github.com/google-ai-edge/mediapipe) by Google, Apache 2.0.
- [OpenCV](https://opencv.org), [pyvirtualcam](https://github.com/letmaik/pyvirtualcam) and [OBS Studio](https://obsproject.com).

If you post something made with it, tag me on Insta @joravarsinghpunia love to see it. 🎄
