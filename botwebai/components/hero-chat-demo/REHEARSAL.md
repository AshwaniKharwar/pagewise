# Homepage demo rehearsal

The scene adapts the `ai-chat` example from Stageshow 1.1.1 (`299140f`). It keeps the typed question, lookup, streamed reply, and source reveal. The artwork uses BotWebAI’s widget over the installation guide, with a tighter crop at phone widths. The completed answer is the opening still. Playback starts when a visitor selects **Watch demo** and holds the answer until replay.

## Browser checks

- In Chrome at 1440px, verified keyboard playback, every beat through the source reveal, the final frame, and the signup and how-it-works links.
- In Chrome at 390px, verified the compact frame, the visible playback button, scrolling the composer into view, skipping to the answer, replay, and resizing during playback.
- At 390px in dark mode with reduced motion, verified the complete still and the absence of animation. The sample uses local copy, and rehearsal isolated it from the live widget and external tracking requests.
- TypeScript, targeted ESLint, and `git diff --check` passed. The vendored kit is covered by TypeScript and excluded from ESLint.

## Film and visual review

Stageshow reported `rehearsal passed` for the 1440px and 390px captures, the named states at 1280px, and the dark reduced-motion still at 390px. The continuous recordings had sampling gaps, so the frame-by-frame motion coverage was inconclusive. The recorder also flagged character-by-character field growth, the intentional reset when a visitor starts playback, and the composer’s text inset relative to the bubble’s outer edge.

The independent review prompted a wider desktop widget, a real script fragment in the docs backdrop, and a playback control above the mobile scene. Close-up captures confirmed the pointer stays clear of the typed text and the draft remains visible until the sent bubble begins to appear. The dark still showed the full answer, source label, and controls within the crop.

Browser verification used Chrome with emulated viewport sizes. Physical phones and other browser engines were outside this rehearsal.

## Site-wide style update

The homepage shares the login illustration, which adapts Stageshow’s `phone-touch` example. The replay retains the `ai-chat` sequence and uses the site’s Instrument Sans, blue accent, and light and dark surfaces. The homepage links to the replay from the opening section. The result stays visible after playback and is the still shown with reduced motion.

- The shared phone illustration passed the still check at 1440px and at 390px in light and dark modes.
- The replay passed the rehearsal gate at 1440px and 390px, in a named-state capture at 1280px, and as a dark reduced-motion still at 390px. The recorder reported gaps in the continuous motion samples and flagged the greeting bubble edge against the inset composer text. A separate Chrome run exercised every playback beat, replay, and the shortcut to the answer.
- The independent mobile review led to removing the panel behind the phone, reducing the weight of the documentation backdrop, and routing the pointer above the composer on its way to Send. The follow-up checked the fitted reduced-motion poster and the send and replay frames in Chrome.
- Chrome smoke checks covered the public pages, mobile password reset, the owner workspace, the dark admin area, and standalone chat. Account and bot data came from browser fixtures. The standalone chat test checked that it still uses an assistant’s configured color.
