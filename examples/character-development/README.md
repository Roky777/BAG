# Pip visual development

An original storm courier model-sheet exercise for the toolkit. The design is based on a large expressive face, a memorable aviator cap, clean shapes, a restrained color palette, and a scarf and tail for secondary motion. ImageGen produced the two original sheets.

The model sheet contains front, side, back, expression and action studies. The second sheet contains transparent key poses. These are visual-development drawings, awaiting consistency cleanup, in-between animation and integration into a production character. The sheet is a starting point for artist-led review.

## Generation instructions

**Model sheet.** A small athletic charcoal-furred fantasy storm courier with ivory muzzle, big eyes, mint teal rain jacket, mustard collar, red scarf, soft dark boots, asymmetrical gold flying cap with enamel wing. Clean professional hand-drawn cel animation, front/side/back at consistent height, four close-up expressions, five physically credible action poses from anticipation through recovery, restrained palette.

**Key pose sheet.** Use the model sheet as the character reference. Six isolated drawings on transparent background in a 3-column by 2-row grid, identical costume and proportions, ready, crouch, jump/reach, closed-fist grip, fall, landing. No rail, props, labels, shadows or motion lines.

The project-relative character-plan.json records the art direction, acting, target game scale, exact source rectangles, and review anchors. Copy the directory into a project's source folder, then run:

```sh
python3 studioctl.py produce PROJECT character_review character-development/character-plan.json
```
