# Pose Ref

A posable 3D mannequin for drawing reference. It works on iPhone, iPad and desktop.

## What it does

- **Body:** an anatomically accurate human body (MakeHuman, CC0) from age 1 to adult, with real proportions and average heights by age, and sliders for body type (female to male), weight and muscle. Figures are smooth like an art mannequin.
- **Pose:** tap a body part to select it, then bend, twist or tilt it. Presets are Stand, Relaxed, Walk, Run, Sit, Kneel, Crawl, Reach and T-pose. You can mirror an arm or leg to the other side, undo changes, and keep the feet on the floor.
- **View:** orbit by dragging and zoom by pinching. Camera presets are Front, ¾, Side and Back, plus Low, Eye-level and High angles. You can turn the figure, choose Shaded, Toon or Silhouette, move the light, and show head guide lines and a floor grid.
- **Comic reference:**
  - Shots: extreme close-up, close-up, medium, full, establishing, worm's eye, bird's eye, and over the shoulder (with two or more characters). A Dutch tilt slider rolls the camera.
  - Frames for a comic page, a wide panel and a tall panel.
  - Action poses: Fight stance, Punch, Kick, Jump, Hero landing, Flying, Falling and Pointing. Hand shapes (fist, open, point, grip, peace, relaxed) for each hand.
  - Ink (black outlines with two-tone shading) and Line art (outlines on white) styles for tracing.
  - Up to 4 characters, each with their own body, face, pose and outfit. Tap any part of any figure to pose it, and place each one with the Left/right and Back/front sliders.
- **Pose from photo:** pick a full-body photo and the figure copies the pose (MediaPipe Pose, runs on your phone; the photo is not uploaded). The photo stays in the corner for comparison.
- **Face looks:** brow style and color, lip color and strength, eye shadow, eyeliner, blush, and facial hair (stubble, mustache, goatee, full beard) with its own color.
- **Fingers:** pose each finger at the knuckle and middle joint within real ranges (the tip joint follows, fingers draw together as they close), spread them, and move the thumb across the palm.
- **Muscles:** biceps, triceps, shoulders, forearms, thighs, hamstrings, calves and glutes bulge when the pose works them; clothes stretch over them.
- **Cloth:** skirts and dresses hang from the waist and drape over the legs and seat in any pose.
- **Drag to pose:** press on a hand or foot and drag; the arm or leg follows (IK), within each joint's limits.
- **Proportion styles:** Realistic, Heroic, Fashion, Manga and Chibi, plus head size, leg and arm length sliders. The head-unit guide updates as you change them.
- **Sketch overlay (View tab):** lay a thumbnail or Procreate sketch over the figure at any opacity, flipped or behind it, to match a pose and camera.
- **Lighting for form:** Studio, Rembrandt, Rim, Top, Under, Noir and Overcast presets, plus direction, height (down to below the figure), key, fill and rim sliders. The figure casts shadows on itself, so you can see the shadow shapes to ink.
- **Horizon and vanishing points (View tab, Guides):** the camera's eye level and the vanishing points of the floor grid, plus a third when the camera tilts, drawn live over the stage.
- **Hand gestures:** tap a hand for 12 gestures (sword grip, pen hold, gun, trigger, pinch, OK, thumbs up, claw, spread, karate chop, holding a cup, phone), built from the per-finger controls so you can fine-tune them.
- **Onion skin (Pose tab):** ghost the current or a saved pose in translucent violet behind the next one, to keep an action readable across panels.
- **Libraries:** save your own poses and whole scenes (every character, outfit, pose and the camera) on the device.
- **Mirror whole pose:** flips the pose left to right. Pose changes ease into place.
- **Export:** PNG at screen size, 2048 px or 4096 px, with a studio, transparent or white background. Transparent drops straight onto a Procreate layer.
- **Styles:** Shaded, Toon, Ink, Line art, Manga (screentone) and Silhouette. Ink styles switch the stage to paper.

Your last body, pose and view settings are saved in your browser.

## Deploy from your iPhone

Vercel watches this repo. Every push to `main` deploys automatically.

1. Open this repo in the GitHub app or on github.com in Safari.
2. Open `index.html`, tap the pencil to edit, then commit to `main`.
3. Vercel rebuilds within about a minute.

You can also ask Claude to make a change and push it.

## Add to your Home Screen

Open the live site in Safari, tap Share, then tap **Add to Home Screen**. It opens full screen like an app.

## Stack

`index.html` loads Three.js 0.160 from a CDN, plus `data/body-data.json` and `data/body.json` (1.5 MB gzipped). There's no build step.

The body data comes from [MakeHuman](https://github.com/makehumancommunity/makehuman) assets, released as CC0. `tools/pack_makehuman.py` rebuilds it from a MakeHuman checkout.
