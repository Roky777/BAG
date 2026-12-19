# Poki and CrazyGames — 300-game animation study

Reviewed 19 December 2026. The sample contains 150 Poki games and 150 CrazyGames games, distinct from the previous Poki-50 study. The official public game catalogs and their linked video previews supplied the material. The decoded previews total 2,856 seconds (47 minutes, 36 seconds). Five evenly spaced still frames per preview were examined in chronological contact sheets, totaling 1,500 frames. Category-balanced selection includes platformers, physics, racing, puzzle, sports, action, simulation and strategy. This is a broad visual survey of published preview footage. Editing, short durations and sparse sampling limit conclusions about exact timing, frame-by-frame acting, input response, audio, rigs and the developers' authoring tools. A listed observation describes the sampled imagery; the following production guidance is our inference.

## Production lessons

| Motion requirement | Examples | BAG production practice |
|---|---|---|
| Shape and identity | Slime Laboratory, Ooze Odyssey, Tag | Draw the character in meaningful action extremes before rigging; preserve material-specific volume, eye placement and readable silhouette. Mesh correctives for deformable bodies. |
| Grounded locomotion | Unicycle Legend, Joyrider, Parkour Race, Moto X3M | Block planted contacts, center of mass and recovery; author wheel/foot alignment and test on ramps and ledges in the real game. |
| Hands and joints | James Gun, Stickman Escape, Ragdoll Archers | Author reach, grab, release and collision poses; evaluate hand anchors against world contacts and inspect near/far layer ordering. |
| Personality | Murder, Kitty Loves Birds, BasketBros | Design gaze, expression, reaction and distinct recovery poses; review face and body together at gameplay size. |
| Impact and recoil | Recoil, Stickman Rebirth, Slice Master | Drive attacks and feedback from the same gameplay event; directional effects, reaction poses and brief recovery clarify consequences. Tune impact readability and input response in live play. |
| Physics and secondary motion | Eggy Car, Ragdoll Drop, Water Polo Ragdoll | Test relative movement of attached and independent objects; author constraints, corrective motion and collision behavior. |
| Camera and composition | G-Switch 4, PolyTrack, Night City Racing | Rehearse camera movement through hazards, preserve target visibility and use intentional framing during high-energy actions. |
| Quiet and reward moments | Little Alchemy 2, Mergest Kingdom, Color Tap | Give simple interactions visible state changes, localized feedback and a distinct completion beat. Keep inactive content readable. |
| Environmental effects | School Cleaning, Drift Boss, Salt & Sulfur | Preserve visible consequences through surface changes, wake, skid or other effects appropriate to the material. |

## Applying the observations

For each new GDD, select a few relevant visual references from the records below. Describe the movement goal and the camera scale independently of reference artwork. For each core action, produce a pose sequence with anticipation, contact, extreme and recovery where appropriate; block whole-body movement before curve polish. Match rigging methods to the character: use meshes and corrective poses for flexible bodies, constraints for grounded contact, independent face controls for acting and appropriate secondary dynamics for accessories. Build a live game rehearsal integrating controls, physics and feedback. Inspect the result at native game size and close-up, including interrupted actions, direction changes and repeated contacts. Keep exact timing values as project-specific hypotheses until measured from the actual game. For audio, input latency and exact animation curves, perform separate live/continuous capture studies.

The evidence inventory below links each game and includes a specific visible observation. The companion JSON includes the official preview URL and decoded duration for reproducibility. No third-party footage is stored in the repository.

## Evidence inventory


| # | Game | Site | Preview | Observed visual evidence |
|---:|---|---|---:|---|
| 1 | [Slime Laboratory 2](https://poki.com/en/g/slime-laboratory-2) | Poki | 6.0s | Green blob elongates down a ledge and re-rounds on platform |
| 2 | [Super Dress](https://poki.com/en/g/super-dress) | Poki | 5.2s | Wardrobe and character changes framed by stage lighting and a zoom transition |
| 3 | [Shape Rush](https://poki.com/en/g/shape-rush) | Poki | 6.0s | Small moving figure distributes visible color/path progress across ground |
| 4 | [Car Circle](https://poki.com/en/g/car-circle) | Poki | 6.0s | Circular traffic follows orbit; impact becomes bright red debris |
| 5 | [Gladiator True Story](https://poki.com/en/g/gladiator-true-story) | Poki | 6.0s | Arena combat conveys hit with concentrated golden flare |
| 6 | [Stickman Climb 2](https://poki.com/en/g/stickman-climb-2) | Poki | 6.0s | Tool-led climbing shows long reach and contrasting mechanical contact points |
| 7 | [Quivershot](https://poki.com/en/g/quivershot) | Poki | 6.0s | Top-down enemies converge and burst into clustered impact puffs |
| 8 | [Dino Simulator](https://poki.com/en/g/dino-simulator) | Poki | 6.0s | Quadruped silhouettes carry weight through different leg positions |
| 9 | [Smash Car Idle 2](https://poki.com/en/g/smash-car-idle-2) | Poki | 6.0s | Machine press travels down toward cars; result reads through compression |
| 10 | [Detective Loupe Puzzle](https://poki.com/en/g/detective-loupe-puzzle) | Poki | 6.0s | Puzzle highlights local evidence with magnifier and framed closeups |
| 11 | [Blast Buddies](https://poki.com/en/g/blast-buddies) | Poki | 6.0s | First-person weapon points toward effects; bright collision bubbles clarify hits |
| 12 | [SpaceHopper](https://poki.com/en/g/spacehopper) | Poki | 6.0s | Small astronaut and planets have distinct scale; flashes mark traversal |
| 13 | [Super Bike the Champion](https://poki.com/en/g/super-bike-the-champion) | Poki | 6.0s | Motorbike and rider tilt together through course corners |
| 14 | [Fashion Legends](https://poki.com/en/g/fashion-legends) | Poki | 6.3s | Runner changes dress silhouette on passing choice gates |
| 15 | [GoBattle 2](https://poki.com/en/g/gobattle2) | Poki | 6.0s | Small avatars and minigame balls retain readable silhouettes against flat grounds |
| 16 | [Crowd Rush](https://poki.com/en/g/crowd-rush) | Poki | 5.7s | Crowd groups compress, grow and spread at number gates |
| 17 | [Lurkers.io](https://poki.com/en/g/lurkers-io) | Poki | 6.0s | Pixel world camera follows terrain and visible projectiles |
| 18 | [SnapStyle Dress Up](https://poki.com/en/g/snapstyle-dress-up) | Poki | 5.8s | Outfit and skin variants preserve the same standing proportions |
| 19 | [Bumper Cars Soccer](https://poki.com/en/g/bumper-cars-soccer) | Poki | 6.0s | Small bumpers pivot and ball moves through clear field markings |
| 20 | [BoxRob 3](https://poki.com/en/g/boxrob-3) | Poki | 6.0s | Lift fork and box are distinct moving elements reaching a loading target |
| 21 | [Oozy's Lab](https://poki.com/en/g/oozys-lab) | Poki | 6.0s | Square character rotates and breaks into fragments around hazard |
| 22 | [Stickman Maze Run](https://poki.com/en/g/stickman-maze-run) | Poki | 5.9s | Runner silhouette shifts between upright, jump and wall approaches |
| 23 | [Earth's Greatest Defender](https://poki.com/en/g/earths-greatest-defender) | Poki | 6.0s | Terrain breaks and bright projectiles localize destruction |
| 24 | [Mom's Diary Cooking Games](https://poki.com/en/g/moms-diary-cooking-games) | Poki | 6.3s | Cooking result uses sparkle and large combo lettering amid static staging |
| 25 | [Top Speed 3D](https://poki.com/en/g/top-speed-3d) | Poki | 6.0s | Car chassis inclines and changes angle as terrain and camera change |
| 26 | [Count Control Legends](https://poki.com/en/g/count-control-legends) | Poki | 8.0s | Crowd collapses and expands with colored gates and explosions |
| 27 | [Zoi: The Escape](https://poki.com/en/g/zoi-the-escape) | Poki | 6.0s | Tiny hops remain readable against large level blocks; red failure screen |
| 28 | [Extreme Off Road Cars](https://poki.com/en/g/extreme-off-road-cars) | Poki | 6.0s | Offroad body pitches and wheels follow rough ground |
| 29 | [Zombroad](https://poki.com/en/g/zombroad) | Poki | 4.9s | Vehicle moves through crowds with blue hit particles trailing |
| 30 | [Doodle God](https://poki.com/en/g/doodle-god) | Poki | 6.0s | Element icons converge into a bright discovery flash |
| 31 | [Tricky Witch](https://poki.com/en/g/tricky-witch) | Poki | 5.9s | Witch leaps and leaves golden particles beside a rising pillar |
| 32 | [Cubies](https://poki.com/en/g/cubies) | Poki | 6.0s | Block characters travel between brightly differentiated floating platforms |
| 33 | [Shady Bears](https://poki.com/en/g/shady-bears) | Poki | 5.9s | Bear silhouettes hop between layered machinery; white dust emphasizes jump |
| 34 | [Sprint League](https://poki.com/en/g/sprint-league) | Poki | 5.8s | Race montage uses exaggerated poses and a celebratory win burst |
| 35 | [Vortelli's Pizza](https://poki.com/en/g/vortellis-pizza) | Poki | 5.6s | Chef changes direction while carried pizza stays level |
| 36 | [Eagle Ride](https://poki.com/en/g/eagle-ride) | Poki | 6.0s | First-person forest movement uses approaching trunks and collision transition |
| 37 | [Little Alchemy 2](https://poki.com/en/g/little-alchemy-2) | Poki | 6.0s | Ingredients rearrange around a radial discovery reveal |
| 38 | [Cryzen.io](https://poki.com/en/g/cryzen-io) | Poki | 6.0s | Weapon and scope framing differentiate aiming and movement |
| 39 | [Stock Car Hero](https://poki.com/en/g/stock-car-hero) | Poki | 6.0s | Chase camera and car banking convey cornering |
| 40 | [Lethal Sniper 3D: Army Soldier](https://poki.com/en/g/lethal-sniper-3d-army-soldier) | Poki | 6.0s | Scope view switches to visible projectile trajectory |
| 41 | [Forgotten Hill Injustice: Chapter I](https://poki.com/en/g/forgotten-hill-injustice-chapter-i) | Poki | 6.1s | Puzzle closeups use framed object states and distinct interaction zones |
| 42 | [Vortella's Dress Up](https://poki.com/en/g/vortellas-dress-up) | Poki | 6.0s | Hair and clothing changes preserve avatar proportions; runway pose rewards completion |
| 43 | [Cheese Dreams](https://poki.com/en/g/cheese-dreams) | Poki | 6.0s | Round cheese changes position through purple mechanical passages |
| 44 | [Ragdoll Shooter](https://poki.com/en/g/ragdoll-shooter) | Poki | 6.0s | Ragdoll bodies rotate amid bright discrete impact bursts |
| 45 | [Winter Clash 3D](https://poki.com/en/g/winter-clash-3d) | Poki | 6.0s | Projectile streaks and red enemy indicators separate combat events |
| 46 | [Hide and Seek](https://poki.com/en/g/hide-and-seek-escape-games) | Poki | 6.8s | Small avatars move through circular bright maze with distinct obstacles |
| 47 | [Killer Snake](https://poki.com/en/g/killer-snake) | Poki | 6.0s | Snake silhouette coils and rears within habitat |
| 48 | [Street Ball Jam](https://poki.com/en/g/street-ball-jam) | Poki | 6.0s | Basketball arc and vertical jump pose align with hoop |
| 49 | [City Cab Rush](https://poki.com/en/g/city-cab-rush) | Poki | 6.8s | Cab tilts between traffic lanes with clear offset |
| 50 | [Talking Tom Drop & Pop](https://poki.com/en/g/talking-tom-drop-and-pop) | Poki | 6.0s | Stacked round characters compress against container boundaries |
| 51 | [Apple Knight: Fight](https://poki.com/en/g/apple-knight-fight) | Poki | 6.0s | Sword attack ring and airborne bodies make combat direction clear |
| 52 | [Sniper Code 2](https://poki.com/en/g/sniper-code-2) | Poki | 6.0s | Scope reticle changes color on target alignment |
| 53 | [Basketball Stars](https://poki.com/en/g/basketball-stars) | Poki | 6.0s | Oversized faces and body poses distinguish basketball players |
| 54 | [Sky Mad](https://poki.com/en/g/sky-mad) | Poki | 6.0s | Aircraft banks around gates with strong near/far scale |
| 55 | [Trapped in the Dollhouse](https://poki.com/en/g/trapped-in-the-dollhouse) | Poki | 6.5s | Room rearrangement breaks into moveable pieces then restores layout |
| 56 | [School Cleaning](https://poki.com/en/g/school-cleaning) | Poki | 6.1s | Water jet reveals clean surface in localized progressively cleared patches |
| 57 | [Snacky Snake](https://poki.com/en/g/snacky-snake) | Poki | 6.0s | Snake bends continuously through densely spaced collectibles |
| 58 | [Unicycle Legend](https://poki.com/en/g/unicycle-legend) | Poki | 6.0s | Unicycle rider leans over axle as terrain grade changes |
| 59 | [Upgrade the CARS](https://poki.com/en/g/upgrade-the-cars) | Poki | 6.0s | Car changes body shape on upgrade gate |
| 60 | [kingsclash.io](https://poki.com/en/g/kingsclash-io) | Poki | 5.4s | Troop crowd spreads and collapses around circular radius markers |
| 61 | [Sector 781](https://poki.com/en/g/sector-781) | Poki | 6.0s | Pixel combat uses small bright projectiles against subdued tiles |
| 62 | [Sides of Gravity](https://poki.com/en/g/sides-of-gravity) | Poki | 6.0s | Gravity puzzle exposes alternate wall orientations through repeated geometric layouts |
| 63 | [Slime Laboratory](https://poki.com/en/g/slime-laboratory) | Poki | 6.0s | Slime shifts from round to pointed and changes shape on moving platform |
| 64 | [Joyrider](https://poki.com/en/g/joyrider) | Poki | 6.0s | Bike and rider rotate together over gaps and curved slopes |
| 65 | [G-Switch](https://poki.com/en/g/gswitch) | Poki | 6.0s | Gravity runner flips between ceiling and floor with high-contrast tracks |
| 66 | [Basketball Superstars](https://poki.com/en/g/basketball-superstars) | Poki | 5.8s | Ball and jumping players staged against fixed hoop and court |
| 67 | [Backrooms Recovery](https://poki.com/en/g/backrooms-recovery) | Poki | 6.0s | First-person corridors show changing light and camera heading |
| 68 | [4th and Goal 2023](https://poki.com/en/g/4th-and-goal-2023) | Poki | 6.0s | Football uses formation motion and large scoring overlay |
| 69 | [Anycolor](https://poki.com/en/g/anycolor) | Poki | 6.0s | Color fills bounded artwork and changes palettes while line art persists |
| 70 | [Bad Ice-Cream 3](https://poki.com/en/g/bad-ice-cream-3) | Poki | 6.0s | Ice blocks change occupancy along grid; characters remain distinguishable |
| 71 | [MR RACER - Car Racing](https://poki.com/en/g/mr-racer-car-racing) | Poki | 6.0s | Car tail view uses road flow and boost trails |
| 72 | [Golf Zero](https://poki.com/en/g/golf-zero) | Poki | 6.0s | Golf character and ball arc between tiny isolated platforms |
| 73 | [Papa Louie: When Pizzas Attack](https://poki.com/en/g/papa-louie-when-pizzas-attack) | Poki | 6.0s | Chef jumps and enemies occupy clear silhouettes on ledges |
| 74 | [Apocalypse Merge](https://poki.com/en/g/apocalypse-merge) | Poki | 5.0s | Grid deployment transitions into crowded battle with black creature silhouettes |
| 75 | [Dogfight](https://poki.com/en/g/dogfight) | Poki | 6.0s | Aircraft and ships use small explosions and smoke on contact |
| 76 | [Kitty Loves Birds](https://poki.com/en/g/kitty-loves-birds) | Poki | 6.0s | Kitten leaps near a bird; confetti marks completion |
| 77 | [MagicLand.io](https://poki.com/en/g/magicland-io) | Poki | 9.4s | Top-down combat separates hits through floating numbers and radial effects |
| 78 | [SuperBattle 2](https://poki.com/en/g/superbattle-2) | Poki | 6.0s | Mini sports switch fields while ball positions remain clear |
| 79 | [Carnado Stunt Car](https://poki.com/en/g/carnado-stunt-car) | Poki | 6.0s | Car boost adds orange trails and changes perspective over gates |
| 80 | [Chess Pro](https://poki.com/en/g/chess-pro) | Poki | 6.0s | Chess board preserves stable camera while piece positions update |
| 81 | [3D Car Simulator](https://poki.com/en/g/3d-car-simulator) | Poki | 6.0s | Car yaw and tire smoke communicate drift |
| 82 | [Duo Vikings](https://poki.com/en/g/duo-vikings) | Poki | 6.0s | Viking characters operate among layered mechanisms and fixed platforms |
| 83 | [Hide and Paint](https://poki.com/en/g/hide-and-paint) | Poki | 6.0s | Paint trail persists across terrain as character crosses it |
| 84 | [Temple Run 2: Spooky Summit](https://poki.com/en/g/temple-run-2-spooky-summit) | Poki | 6.0s | Runner travels through themed obstacles with coin paths and speed flashes |
| 85 | [Plane Wars](https://poki.com/en/g/plane-wars) | Poki | 6.0s | Planes bank against horizon with different silhouettes |
| 86 | [Temple Run 2: Frozen Shadows](https://poki.com/en/g/temple-run-2-frozen-shadows) | Poki | 6.0s | Runner follows coin lines through contrasting ice/cave lighting |
| 87 | [Life Choices: Life Simulator](https://poki.com/en/g/life-choices-life-simulator) | Poki | 6.0s | Life-choice portrait and age change with card transitions |
| 88 | [World Soccer Champions](https://poki.com/en/g/world-soccer-champions) | Poki | 6.0s | Kicker winds up and goalkeeper extends into a dive |
| 89 | [Truck Loader 5](https://poki.com/en/g/truck-loader-5) | Poki | 6.0s | Loader wheels and arm align machinery with crates and slopes |
| 90 | [PixLinks](https://poki.com/en/g/pixlinks) | Poki | 7.8s | Tiles highlight matched icons and shift board arrangement |
| 91 | [Temple of Boom](https://poki.com/en/g/temple-of-boom) | Poki | 6.0s | Muzzle flash contrasts with tiny pixel fighters |
| 92 | [Ninja vs EVILCORP](https://poki.com/en/g/ninja-vs-evilcorp) | Poki | 6.0s | Maze ninja movement paired with triangular vision zones |
| 93 | [MineFun.io](https://poki.com/en/g/minefun-io) | Poki | 6.0s | Voxel avatar movement and first-person tool position vary by activity |
| 94 | [Stickman Dragon Fight](https://poki.com/en/g/stickman-dragon-fight) | Poki | 6.0s | Energy crescents and beam trails dominate attack silhouettes |
| 95 | [Monsters' Wheels Special](https://poki.com/en/g/monsters-wheels-special) | Poki | 6.0s | Monster truck suspension follows hill contours |
| 96 | [Bowling Champion](https://poki.com/en/g/bowling-champion) | Poki | 6.0s | Pins scatter on ball contact and reward burst fills screen |
| 97 | [NSR Street Car Racing](https://poki.com/en/g/nsr-street-car-racing) | Poki | 6.0s | Neon underglow tracks car body through turns |
| 98 | [Mallet Mania](https://poki.com/en/g/malletmania) | Poki | 6.0s | Mallet swing changes ball position across isometric ledges |
| 99 | [3D Arena Racing](https://poki.com/en/g/3d-arena-racing) | Poki | 6.0s | White exhaust puffs trace car movement on dark track |
| 100 | [Draw To Smash: Logic Puzzle](https://poki.com/en/g/draw-to-smash-logic-puzzle) | Poki | 6.0s | Drawn solid shape falls and creates yellow debris on impact |
| 101 | [Arrow Pathway](https://poki.com/en/g/arrow-pathway) | Poki | 6.0s | Directional arrows remain visible as blocks change position |
| 102 | [Cactu-Sama 2](https://poki.com/en/g/cactu-sama-2) | Poki | 6.0s | Stacked cactus segments change height beside obstacles |
| 103 | [Test Subject Arena 2](https://poki.com/en/g/test-subject-arena-2) | Poki | 6.0s | Small combatants navigate glowing platforms and projectiles |
| 104 | [Police vs Thief](https://poki.com/en/g/police-vs-thief) | Poki | 6.7s | Police car drifts and changes heading around target vehicle |
| 105 | [Pilot Life](https://poki.com/en/g/pilot-life) | Poki | 6.0s | Plane banks relative to ring and horizon |
| 106 | [G-Switch 4](https://poki.com/en/g/g-switch-4) | Poki | 6.0s | Runner follows curving gravity paths with readable opposing surfaces |
| 107 | [Stickman Escape](https://poki.com/en/g/stickman-escape) | Poki | 5.8s | Stick figures rotate around rope and platform boundaries |
| 108 | [Free Skate](https://poki.com/en/g/free-skate) | Poki | 4.0s | Skater crouches and shifts body relative to board and ramps |
| 109 | [City Rider](https://poki.com/en/g/city-rider) | Poki | 6.0s | Car body reflections and camera perspectives change during movement |
| 110 | [Brainrot Puzzle](https://poki.com/en/g/brainrot-puzzle) | Poki | 6.0s | Image pieces reveal assembled illustration through snapping |
| 111 | [Flip Pounce](https://poki.com/en/g/flip-pounce) | Poki | 5.0s | Pounce action uses explicit trajectory line and completion pop |
| 112 | [Slime Dunk!](https://poki.com/en/g/slime-dunk) | Poki | 6.0s | Slime deforms around ball and colorful obstacles; confetti reward |
| 113 | [Big Tower Tiny Square 2](https://poki.com/en/g/big-tower-tiny-square-2) | Poki | 6.0s | Tiny square contrasts against hazardous red surfaces |
| 114 | [Street Slickers](https://poki.com/en/g/street-slickers) | Poki | 6.0s | Vehicle and blocky avatar switch between grounded and airborne poses |
| 115 | [Murder](https://poki.com/en/g/murder) | Poki | 6.0s | Expressive eyes and bent arm distinguish sneaking and surprise |
| 116 | [Vectaria.io](https://poki.com/en/g/vectaria-io) | Poki | 6.0s | Voxel character and hand-held objects occupy stable relative positions |
| 117 | [Noob Archer 2](https://poki.com/en/g/noob-archer-2) | Poki | 6.7s | Archer and target rotate after projectile strikes |
| 118 | [Water Polo Ragdoll](https://poki.com/en/g/water-polo-ragdoll) | Poki | 6.0s | Ragdoll swimmers extend limbs around ball with visible waterline |
| 119 | [Dino Survivor](https://poki.com/en/g/dino-survivor) | Poki | 6.0s | Dinosaurs have distinct silhouettes and a heart reaction |
| 120 | [Tag](https://poki.com/en/g/tag) | Poki | 6.0s | Round tag characters bounce between red-edged platforms |
| 121 | [Morph Balls](https://poki.com/en/g/morph-balls) | Poki | 5.9s | Rolling ball changes material and silhouette across track gates |
| 122 | [Test Subject Complete](https://poki.com/en/g/test-subject-complete) | Poki | 6.0s | Tiny character moves around illuminated laboratory surfaces |
| 123 | [Supercars City](https://poki.com/en/g/supercars-city) | Poki | 6.0s | Car drifts and tips dramatically on city ramps |
| 124 | [Tower Destiny Survive](https://poki.com/en/g/tds-tower-destiny-survive) | Poki | 6.0s | Tower and enemy crowd communicate combat through flashes and movement |
| 125 | [Rocket Clash 3D](https://poki.com/en/g/rocket-clash-3d) | Poki | 6.0s | Third-person weapon flash and arrows indicate targets |
| 126 | [Crossy Road](https://poki.com/en/g/crossy-road) | Poki | 6.0s | Voxel chicken travels on grid among continuously moving traffic |
| 127 | [Forgotten Hill Disillusion: The Library](https://poki.com/en/g/forgotten-hill-disillusion-the-library) | Poki | 6.0s | Object closeups and diagrams provide visual puzzle continuity |
| 128 | [Soccer 5](https://poki.com/en/g/soccer-5) | Poki | 6.3s | Soccer tokens slide over field with easily tracked ball |
| 129 | [Moving Truck: Construction](https://poki.com/en/g/moving-truck-construction) | Poki | 6.0s | Truck and cargo rotate independently on slope and seesaw |
| 130 | [Blockpost 2.0](https://poki.com/en/g/blockpost-2-0) | Poki | 6.0s | First-person weapon foreground remains identifiable through shots |
| 131 | [James Gun](https://poki.com/en/g/james-gun) | Poki | 6.0s | Body hangs and swings from hand contact points |
| 132 | [Mimelet](https://poki.com/en/g/mimelet) | Poki | 6.0s | Small character hops across layered terrain with ability-specific appearance |
| 133 | [Soccer REAL](https://poki.com/en/g/soccer-real) | Poki | 6.0s | Soccer run and kick poses align with target and goalkeeper motion |
| 134 | [Recoil](https://poki.com/en/g/recoil) | Poki | 5.6s | Recoil launches character opposite firearm direction with debris |
| 135 | [Stickman Fighter: Epic Battle](https://poki.com/en/g/stickman-fighter-epic-battle) | Poki | 6.0s | Stick figure extends into kicks; victims tumble and reward text appears |
| 136 | [Parkour Race](https://poki.com/en/g/parkour-race) | Poki | 6.0s | Parkour runner traverses rails and walls with dramatic body tilt |
| 137 | [Forgotten Hill: The Wardrobe 4](https://poki.com/en/g/forgotten-hill-the-wardrobe-4) | Poki | 6.0s | Closeups of mechanisms and props replace movement in quiet puzzles |
| 138 | [Cubevalley.io](https://poki.com/en/g/cubevalleyio) | Poki | 5.3s | Voxel combat places bright effects around attacking figures |
| 139 | [Burnin' Rubber 5 XS](https://poki.com/en/g/burnin-rubber-5-xs) | Poki | 6.0s | Car weapon flash, speed streak and takedown typography reinforce hits |
| 140 | [Who Is?](https://poki.com/en/g/who-is) | Poki | 6.0s | Cartoon puzzle changes expressions and magnified clue visibility |
| 141 | [Ooze Odyssey](https://poki.com/en/g/ooze-odyssey) | Poki | 6.0s | Ooze extends across blocks with readable green trail |
| 142 | [Toxic](https://poki.com/en/g/toxic) | Poki | 6.0s | Hazardous lab places jump poses above glowing liquid |
| 143 | [Max and Mink](https://poki.com/en/g/max-and-mink) | Poki | 6.0s | Paired creatures stack into different shapes to reach ledges |
| 144 | [Rio Rex](https://poki.com/en/g/rio-rex) | Poki | 6.0s | Dinosaur attack and fire effects concentrate near mouth and target |
| 145 | [Ragdoll Drop](https://poki.com/en/g/ragdoll-drop) | Poki | 6.0s | Jointed ragdoll folds and rotates around mechanical obstacles |
| 146 | [Box Tower](https://poki.com/en/g/box-tower) | Poki | 6.0s | Tower blocks align and stack before camera reveals growing height |
| 147 | [Cube Builder](https://poki.com/en/g/cube-builder) | Poki | 5.7s | Voxel material cubes scatter and form new geometry |
| 148 | [Blumgi Soccer](https://poki.com/en/g/blumgi-soccer) | Poki | 6.4s | Small mascot kicks ball through pastel platforms with particles |
| 149 | [PolyTrack](https://poki.com/en/g/polytrack) | Poki | 6.0s | Car rotates in banked tunnels with stable contrasting chassis |
| 150 | [Bubbles 2](https://poki.com/en/g/bubbles-2) | Poki | 6.2s | Bubble projectile travels into matching clusters that change board occupancy |
| 151 | [Crazy Combos](https://www.crazygames.com/game/crazy-combos) | CrazyGames | 12.1s | Platform action uses layered neon lighting and contrasting character silhouette |
| 152 | [City Chaos Sandbox](https://www.crazygames.com/game/city-chaos-sandbox) | CrazyGames | 11.4s | Structures fragment into debris clouds and secondary explosions |
| 153 | [The Cat in Yellow](https://www.crazygames.com/game/the-ragdoll-cat-bgr) | CrazyGames | 12.7s | Cat crouches and reacts to objects; lighting changes set suspense |
| 154 | [Snow Rider 3D](https://www.crazygames.com/game/snow-rider-3d) | CrazyGames | 10.0s | Sled ground flow and snow particles emphasize movement |
| 155 | [Rocket Fling](https://www.crazygames.com/game/rocket-fling) | CrazyGames | 10.6s | Launcher arm releases rocket with long luminous thrust trail |
| 156 | [No Pain No Gain - Ragdoll Sandbox](https://www.crazygames.com/game/no-pain-no-gain---ragdoll-sandbox) | CrazyGames | 10.0s | Physics character interacts with spinning arms and fire across varied obstacles |
| 157 | [Imagine Island: Angry Birds Takeover](https://www.crazygames.com/game/imagine-island) | CrazyGames | 12.8s | Isometric world reveals costume and discovery rewards with large effects |
| 158 | [Count Masters: Stickman Games](https://www.crazygames.com/game/count-masters-stickman-games) | CrazyGames | 13.3s | Crowds converge on rival groups while leader pose stays distinct |
| 159 | [Sniper Shot: Bullet Time](https://www.crazygames.com/game/sniper-shot-bullet-time) | CrazyGames | 12.5s | Projectile closeup and reaction pose clarify impact |
| 160 | [Ramp Car VS Police: CHASE](https://www.crazygames.com/game/ramp-car-vs-police-chase-psm) | CrazyGames | 10.8s | Car chase uses varied angles and visible acceleration glow |
| 161 | [Soccer Lat: 3D Football Online](https://www.crazygames.com/game/soccer-lat-3d-football-online) | CrazyGames | 10.5s | Football runners have grounded shadows and changing stride poses |
| 162 | [Designville: Merge & Design](https://www.crazygames.com/game/designville-merge-design) | CrazyGames | 18.5s | Room renovation uses sparkle transition and expressive character staging |
| 163 | [SkillWarz](https://www.crazygames.com/game/skillwarz) | CrazyGames | 13.0s | First-person firearm and aim sight move with viewpoint |
| 164 | [2048](https://www.crazygames.com/game/2048) | CrazyGames | 12.4s | Number tiles relocate and merge within stable grid |
| 165 | [SaltySeas.io](https://www.crazygames.com/game/saltyseas-io) | CrazyGames | 20.0s | Ship rigging and water movement frame ship traversal |
| 166 | [Immortal: Dark Slayer](https://www.crazygames.com/game/immortal-dark-slayer) | CrazyGames | 12.8s | Melee attacks produce colored crescents and central flashes |
| 167 | [Bad Cat Prankster](https://www.crazygames.com/game/bad-cat-angry-granny-prankster) | CrazyGames | 9.0s | Cat-view objects and chase warning change scene intensity |
| 168 | [Timber Trek: Idle Lumberjack](https://www.crazygames.com/game/timber-trek-idle-lumberjack) | CrazyGames | 10.2s | Small workers and trees show progressive settlement change |
| 169 | [Haystack Hunter](https://www.crazygames.com/game/haystack-hunter) | CrazyGames | 13.3s | Haystack visibly erodes and reveals reward panel |
| 170 | [Rob a Garden](https://www.crazygames.com/game/rob-a-garden) | CrazyGames | 10.9s | Egg reward and glowing objects emphasize collection |
| 171 | [Offroad Island](https://www.crazygames.com/game/offroad-island) | CrazyGames | 14.9s | Offroad vehicle pitches on snow and splashes in water |
| 172 | [Runespire: Idle Tower Defense](https://www.crazygames.com/game/runespire-idle-tower-defense) | CrazyGames | 12.7s | Tower projectiles and boss defeat flash signal combat milestones |
| 173 | [99 Nights Online](https://www.crazygames.com/game/99-nights-online) | CrazyGames | 8.8s | Character movement through changing night lighting and enemy proximity |
| 174 | [Hexanaut.io](https://www.crazygames.com/game/hexanaut-io) | CrazyGames | 20.0s | Territory trail outlines area before tiles fill in |
| 175 | [Demolition Derby 3](https://www.crazygames.com/game/demolition-derby-3) | CrazyGames | 10.2s | Car heading changes with trailing camera and changing ground surface |
| 176 | [Animal Warfare](https://www.crazygames.com/game/animal-warfare) | CrazyGames | 17.2s | Animals charge into dense group and stars mark attack; confetti reward |
| 177 | [Drift Boss](https://www.crazygames.com/game/drift-boss) | CrazyGames | 8.7s | Car turns sharply with persistent dark skid marks |
| 178 | [Salt & Sulfur](https://www.crazygames.com/game/salt-sulfur) | CrazyGames | 13.0s | Ships fire and leave water wakes and smoke |
| 179 | [Miami Rideout](https://www.crazygames.com/game/miami-rideout-edt) | CrazyGames | 12.3s | Motorbike wheelie and avatar poses convey attitude |
| 180 | [Tiny Fishing](https://www.crazygames.com/game/tiny-fishing) | CrazyGames | 17.2s | Fishing hook collects distinct fish; currency labels follow catch |
| 181 | [Chaos Hoops](https://www.crazygames.com/game/chaos-hoops) | CrazyGames | 20.0s | Basketball jump and long colored ball arc clearly separated from court |
| 182 | [Who Dies Last?](https://www.crazygames.com/game/who-dies-last) | CrazyGames | 12.7s | Small ragdolls fall into hazards and change body orientation |
| 183 | [Miniblox](https://www.crazygames.com/game/miniblox) | CrazyGames | 19.9s | First-person tool attacks shift viewpoint and use red damage tint |
| 184 | [Man Runner 2048](https://www.crazygames.com/game/man-runner-2048) | CrazyGames | 19.4s | Runner gains different color and scale as gates pass |
| 185 | [Hoop World 3D](https://www.crazygames.com/game/hoop-world-3d) | CrazyGames | 6.6s | Airborne player flips from hoop toward next platform; camera follows |
| 186 | [Escape Road](https://www.crazygames.com/game/escape-road-asm) | CrazyGames | 12.0s | Cars collide and scatter on legible isometric streets |
| 187 | [London Padel Club](https://www.crazygames.com/game/london-padel-club) | CrazyGames | 11.7s | Player reaches and repositions relative to padel net |
| 188 | [Numicolor](https://www.crazygames.com/game/numicolor) | CrazyGames | 13.3s | Numbered shapes fill progressively to reveal illustration |
| 189 | [Redcoats.io](https://www.crazygames.com/game/redcoats-io-rcr) | CrazyGames | 20.0s | Horse and rider silhouette follows terrain; weapon switches framing |
| 190 | [Find The Cow](https://www.crazygames.com/game/find-the-cow-lqn) | CrazyGames | 13.2s | Grid clue feedback changes cell colors and marks |
| 191 | [OpenGuessr - Geo Guessing](https://www.crazygames.com/game/openguessr) | CrazyGames | 11.9s | Map overlay transitions from street viewpoint to spatial puzzle |
| 192 | [Stickman Rebirth](https://www.crazygames.com/game/stickman-rebirth) | CrazyGames | 7.4s | Stick fighters extend and rotate around bright sword trails; combos visible |
| 193 | [Country Life Meadows](https://www.crazygames.com/game/country-life-meadows) | CrazyGames | 13.3s | Farm scene shows animals changing position and crops filling rows |
| 194 | [ASMR Relaxing Mini Games](https://www.crazygames.com/game/asmr-relaxing-mini-games) | CrazyGames | 6.8s | Interactive objects deform or shift material in tactile demonstrations |
| 195 | [Chest Captain: Idle RPG](https://www.crazygames.com/game/chest-captain-idle-rpg) | CrazyGames | 13.3s | Ship battle and chest rewards alternate through color-rich effects |
| 196 | [+1 Speed Keyboard Obby](https://www.crazygames.com/game/1-speed-keyboard-obby) | CrazyGames | 12.6s | Runner leaves a cyan trail across oversized keys |
| 197 | [Moto X3M](https://www.crazygames.com/game/moto-x3m) | CrazyGames | 10.6s | Bike rotates through airborne flips with stable rider relationship |
| 198 | [Tower Swap](https://www.crazygames.com/game/tower-swap) | CrazyGames | 20.0s | Tile swaps change defense board and wave lighting |
| 199 | [Meeland.io](https://www.crazygames.com/game/meeland-io) | CrazyGames | 7.1s | Different minigames use distinct avatar silhouettes and scene framing |
| 200 | [Boxity.io](https://www.crazygames.com/game/bloxity-io) | CrazyGames | 6.1s | Runner paths across bright lettered keys with directional movement |
| 201 | [Racing Limits](https://www.crazygames.com/game/racing-limits) | CrazyGames | 16.1s | Vehicle handling shown through cockpit hand/steering and external views |
| 202 | [Scrap Wild](https://www.crazygames.com/game/scrap-wild-mfd) | CrazyGames | 12.3s | Scrap piles grow and mechanical processing changes their size |
| 203 | [Obby Sneeze Escape +1](https://www.crazygames.com/game/obby-sneeze-escape-1) | CrazyGames | 12.1s | Character leaps across water and lava with colored speed trail |
| 204 | [Raftcraft](https://www.crazygames.com/game/raftcraft) | CrazyGames | 13.0s | Raft grows from small platform to elaborate vessel |
| 205 | [Dead Land: Survival](https://www.crazygames.com/game/dead-land-survival) | CrazyGames | 13.3s | Melee swing flash and red hit reaction followed by level-up |
| 206 | [Growden.io](https://www.crazygames.com/game/grow-a-garden---growden-io) | CrazyGames | 6.1s | Farmer holds tool near crop and moves between plots |
| 207 | [Giantfall](https://www.crazygames.com/game/giantfall) | CrazyGames | 10.2s | Giant machine tilts above tiny ground figure, creating strong scale |
| 208 | [Playground Man! Ragdoll Show!](https://www.crazygames.com/game/ragdoll-break) | CrazyGames | 14.7s | Ragdoll and tower structure demonstrate physical collapse |
| 209 | [Escape the Giant Cat](https://www.crazygames.com/game/escape-the-giant-cat-mco) | CrazyGames | 13.3s | Tiny character navigates oversized domestic objects and stairs |
| 210 | [Barry's Prison Escape!](https://www.crazygames.com/game/barry-s-prison-escape-obby) | CrazyGames | 13.0s | Guard gestures widely and player jumps across colored obstacles |
| 211 | [+1 Jump Obby Escape Keyboard](https://www.crazygames.com/game/1-jump---obby-escape-keyboard) | CrazyGames | 9.1s | Avatar jumps through colorful keys and reward rings with speed lines |
| 212 | [MX Offroad Master](https://www.crazygames.com/game/mx-offroad-master) | CrazyGames | 19.9s | Cyclist leans and tracks narrow paths over differing terrain |
| 213 | [8 Ball Pool Billiards Multiplayer](https://www.crazygames.com/game/8-ball-pool-billiards-multiplayer) | CrazyGames | 12.9s | Pool ball positions change with cue guide and pocket contact |
| 214 | [Color Tap: Coloring by Numbers](https://www.crazygames.com/game/color-tap-coloring-by-numbers) | CrazyGames | 13.3s | Artwork progressively fills and shifts into completion gallery |
| 215 | [Assault Bots](https://www.crazygames.com/game/bot-machines) | CrazyGames | 13.7s | Robot moves over rugged terrain and emits localized projectile flashes |
| 216 | [Hidden Objects](https://www.crazygames.com/game/hidden-objects) | CrazyGames | 12.4s | Hidden-object selections update checklist against persistent illustrated world |
| 217 | [Bullet Force](https://www.crazygames.com/game/bullet-force-multiplayer) | CrazyGames | 13.4s | Weapon aim, smoke and muzzle flash separate shooting from traversal |
| 218 | [Boss Stickman - Fighting Stick It](https://www.crazygames.com/game/boss-stickman---fighting-stick-it) | CrazyGames | 18.0s | Glowing stick bodies climb and strike against dark interiors |
| 219 | [Bear's Fish Farm](https://www.crazygames.com/game/bear-s-fish-farm) | CrazyGames | 12.0s | Farm machinery moves resources through connected stations |
| 220 | [Snowball Rush](https://www.crazygames.com/game/snowball-rush-tcp) | CrazyGames | 13.3s | Snowball rolls and grows beside moving avatar |
| 221 | [Fidget Spinner Idle](https://www.crazygames.com/game/fidget-spinner-idle-mtd) | CrazyGames | 11.8s | Spinner rotations surrounded by evolving rings and particles |
| 222 | [Slime Tower Heist](https://www.crazygames.com/game/slime-tower-heist) | CrazyGames | 11.3s | Slime changes scale with growth reward and glowing ring |
| 223 | [Extreme Bike Driving](https://www.crazygames.com/game/crazy-bike-simulator) | CrazyGames | 16.9s | Rider leans into motorcycle turns and changes vehicle |
| 224 | [Bloons Tower Defense 3](https://www.crazygames.com/game/bloons-tower-defense-3) | CrazyGames | 10.0s | Colored balloons follow narrow path past fixed towers |
| 225 | [Blombo.io](https://www.crazygames.com/game/blombo-io) | CrazyGames | 10.0s | Expressive stylized avatars have large eyes and varied activity poses |
| 226 | [Conquest.io](https://www.crazygames.com/game/conquest-io) | CrazyGames | 11.6s | Map units move across terrain and explosions localize conflict |
| 227 | [Crazy Grand Prix](https://www.crazygames.com/game/crazy-grand-prix) | CrazyGames | 20.0s | Race car moves from grid staging to track with countdown signals |
| 228 | [Auto Manufacturing Empire](https://www.crazygames.com/game/auto-manufacturing-empire-ref) | CrazyGames | 9.7s | Conveyor moves car through mechanical assembly and color changes |
| 229 | [OvO Game](https://www.crazygames.com/game/ovo) | CrazyGames | 8.6s | Minimal character flips and arcs over monochrome spike hazards |
| 230 | [Dear Travellers](https://www.crazygames.com/game/dear-travellers---airline-chaos) | CrazyGames | 13.1s | Ragdoll passengers and objects move in aircraft with exaggerated scale |
| 231 | [Firestone – Idle Clicker Online RPG](https://www.crazygames.com/game/firestone-idle-rpg) | CrazyGames | 10.5s | Party members attack amid repeated sparkles and floating numbers |
| 232 | [Farm Merge Valley](https://www.crazygames.com/game/farm-merge-valley) | CrazyGames | 10.2s | Farm merge objects rearrange while background remains stable |
| 233 | [Ragdoll Archers](https://www.crazygames.com/game/ragdoll-archers) | CrazyGames | 10.2s | Archers extend arms and fall after arrow hits |
| 234 | [Ragdoll Racing: Extreme Downhill!](https://www.crazygames.com/game/ragdoll-racing-extreme-downhill) | CrazyGames | 10.0s | Ragdoll racers rotate independently as vehicles descend ramps |
| 235 | [Bloxd.io](https://www.crazygames.com/game/bloxdhop-io) | CrazyGames | 6.5s | Voxel combat changes held object and opponent position |
| 236 | [Coin Run](https://www.crazygames.com/game/coin-run) | CrazyGames | 13.2s | Coin stacks and collection paths emphasize forward progress |
| 237 | [Keyboard Obby: +1 Speed](https://www.crazygames.com/game/keyboard-obby-1-speed) | CrazyGames | 10.9s | Avatar travels among colored letter keys with strong stage perspective |
| 238 | [Case Simulator: Cars](https://www.crazygames.com/game/case-simulator-cars) | CrazyGames | 13.2s | Car drifting uses rotated chassis and changing external camera |
| 239 | [BasketBros](https://www.crazygames.com/game/basketbros) | CrazyGames | 7.7s | Dunk pose and oversized reaction text make impact expressive |
| 240 | [Block Blaster](https://www.crazygames.com/game/block-puzzle-master) | CrazyGames | 10.4s | Blocks snap to grid and row clearing changes occupied area |
| 241 | [FNaF Shooter](https://www.crazygames.com/game/fnaf-shooter) | CrazyGames | 19.7s | Animatronic silhouettes and hit flashes emerge from spotlight in darkness |
| 242 | [Arkadium's Bubble Shooter](https://www.crazygames.com/game/arkadium-s-bubble-shooter) | CrazyGames | 11.8s | Colored bubble groups shift as shots reach overhead clusters |
| 243 | [Piles of Mahjong](https://www.crazygames.com/game/piles-of-mahjong-jhb) | CrazyGames | 8.6s | Mahjong tiles scatter in loose piles; selected tiles accumulate below |
| 244 | [Warlord: Fantasy RPG](https://www.crazygames.com/game/warlord-fantasy-rpg) | CrazyGames | 11.3s | Melee impact and damage feedback precede victory and equipment screen |
| 245 | [Evolution Animals +1](https://www.crazygames.com/game/evolution-animals-1) | CrazyGames | 19.2s | Animal runner changes environment and obstacle silhouettes |
| 246 | [Eggy Car](https://www.crazygames.com/game/eggy-car) | CrazyGames | 5.8s | Egg rolls relative to vehicle while chassis pitches over slopes |
| 247 | [Eat Earth](https://www.crazygames.com/game/eat-earth) | CrazyGames | 12.4s | Mining area fills with debris and reward counters as terrain is removed |
| 248 | [Escape Tsunami for Brainrots!](https://www.crazygames.com/game/escape-tsunami-for-brainrots-wfe) | CrazyGames | 15.4s | Tiny characters navigate approaching wall of water and collectible creatures |
| 249 | [Indian Bike Driving 3D](https://www.crazygames.com/game/indian-bike-driving-3d) | CrazyGames | 20.0s | Character transitions between bike riding and running, then explosion |
| 250 | [Evil Tower](https://www.crazygames.com/game/evil-tower-lli) | CrazyGames | 11.5s | Tower attack radii expand and combat effects cluster around center |
| 251 | [FrontWars.io](https://www.crazygames.com/game/frontwars-io) | CrazyGames | 11.9s | Map highlights and circular conflict effects mark changing territory |
| 252 | [Openfront](https://www.crazygames.com/game/openfront-gsw) | CrazyGames | 12.2s | Region colors and troop counts update as territory spreads |
| 253 | [Obby: Parkour with Ragdoll](https://www.crazygames.com/game/obby-parkour-with-ragdoll) | CrazyGames | 20.0s | Avatar runs, hangs and balances on rotating colorful obstacles |
| 254 | [Rubble Town](https://www.crazygames.com/game/rubble-town-xga) | CrazyGames | 13.0s | Weapon attacks produce large explosions, debris and light effects |
| 255 | [Helix Jump](https://www.crazygames.com/game/helix-jump) | CrazyGames | 15.1s | Stacked helix rotates while ball descends and score rises |
| 256 | [Supermarket Brawl](https://www.crazygames.com/game/supermarket-brawl) | CrazyGames | 13.3s | First-person weapon strikes create white shards and scattered shelves |
| 257 | [Grand Survival](https://www.crazygames.com/game/grand-survival-cfk) | CrazyGames | 12.7s | Cinematic character expression and raft tilt frame shark threat |
| 258 | [Hole.io](https://www.crazygames.com/game/hole-io-uyt) | CrazyGames | 19.2s | Circular hole grows and swallows objects at changing scale |
| 259 | [8 Ball Pool](https://www.crazygames.com/game/8-ball-pool-wyr) | CrazyGames | 15.0s | Pool shot line and ball positions remain clear against fixed table |
| 260 | [Ragdoll Throw Challenge](https://www.crazygames.com/game/ragdoll-throw-challenge) | CrazyGames | 9.4s | Jointed thrower bends and releases projectile toward target |
| 261 | [Become Brainrot Online RP](https://www.crazygames.com/game/become-brainrot-online-rp) | CrazyGames | 14.6s | Round mascots show expressive faces and distinct obstacle activities |
| 262 | [Snake: Eat or Run!](https://www.crazygames.com/game/snake-eat-or-run) | CrazyGames | 10.4s | Segmented snake advances through number gates with visible length |
| 263 | [Aozora Spike! Highschool Volleyball](https://www.crazygames.com/game/aozora-spike-highschool-volleyball) | CrazyGames | 13.2s | Volleyball figures extend and jump while ball arc stays readable |
| 264 | [Heatfield](https://www.crazygames.com/game/heatfield) | CrazyGames | 12.4s | Car headlights, boost and colored trails accent high-speed motion |
| 265 | [Unmatched Ego 2](https://www.crazygames.com/game/unmatched-ego-2) | CrazyGames | 13.3s | Soccer character stretches into aerial kick with ball trail and closeup |
| 266 | [Piece of Cake: Merge and Bake](https://www.crazygames.com/game/piece-of-cake-merge-and-bake) | CrazyGames | 16.6s | Merge interactions produce bright radial effects among small food icons |
| 267 | [Wobrix.io](https://www.crazygames.com/game/wobrix-io) | CrazyGames | 10.0s | Weapon silhouettes and scope communicate first-person action |
| 268 | [Gin Rummy Mania](https://www.crazygames.com/game/gin-rummy-zal) | CrazyGames | 12.2s | Card selection uses hovering hand and celebratory starburst text |
| 269 | [Slice Master](https://www.crazygames.com/game/slice-master) | CrazyGames | 11.9s | Blade rotates through objects and cut fragments scatter |
| 270 | [Crazy Office: Slap and Smash!](https://www.crazygames.com/game/crazy-office-slap-and-smash) | CrazyGames | 9.6s | Office characters recoil after bat contact and furniture moves |
| 271 | [Obby Fish for Egg](https://www.crazygames.com/game/obby-fish-for-egg) | CrazyGames | 16.5s | Fishing avatar movement leaves water spray and catch reveal |
| 272 | [Space Waves](https://www.crazygames.com/game/space-waves) | CrazyGames | 13.2s | Angular wave trail clearly traces player direction through tight gaps |
| 273 | [Tiny Tribes](https://www.crazygames.com/game/tiny-tribes) | CrazyGames | 12.9s | Strategic map zoom reveals construction and units at different scales |
| 274 | [Obby: +1 Laser to Break Walls](https://www.crazygames.com/game/obby-1-laser-to-break-walls-pks) | CrazyGames | 18.7s | Laser beams and ring effects mark obstacle destruction |
| 275 | [Moto X3M 5: Pool Party](https://www.crazygames.com/game/moto-x3m-pool-party) | CrazyGames | 12.0s | Rider and bike flip together against strongly contrasted ramps |
| 276 | [UnderDark: Defense](https://www.crazygames.com/game/underdark-defense) | CrazyGames | 10.0s | Dark dungeon uses concentrated bright attack effects around hero |
| 277 | [Rusty Roadtrip](https://www.crazygames.com/game/rusty-roadtrip) | CrazyGames | 13.3s | Vehicle exterior assembly changes cockpit view and wheel state |
| 278 | [Cubes 2048.io](https://www.crazygames.com/game/cubes-2048-io) | CrazyGames | 19.5s | Connected cubes follow leading block through turns and merge |
| 279 | [Night City Racing](https://www.crazygames.com/game/night-city-racing) | CrazyGames | 19.9s | Car ramps and rings use camera rotation and boost glow |
| 280 | [Loot & Bolt](https://www.crazygames.com/game/loot-bolt) | CrazyGames | 11.7s | Top-down figure moves through smoke and circular interaction zones |
| 281 | [Portal Escape](https://www.crazygames.com/game/portal-escape) | CrazyGames | 20.0s | Portal colors and beam line clarify spatial puzzle connections |
| 282 | [War the Knights](https://www.crazygames.com/game/war-the-knights) | CrazyGames | 16.9s | Soldiers swing weapons and tumble on terrain from first-person view |
| 283 | [Pirates of the Caribbean: ToW](https://www.crazygames.com/game/pirates-of-the-caribbean-tow) | CrazyGames | 10.4s | Island overview transitions to portrait-led dialogue and unit placement |
| 284 | [Goods Triple Match 3D](https://www.crazygames.com/game/goods-triple-match-3d) | CrazyGames | 16.2s | Shelf objects rearrange into matching groups within stable grid |
| 285 | [Duck Playground 3D](https://www.crazygames.com/game/duck-playground-3d-jeb) | CrazyGames | 15.6s | First-person tool points at objects and targeted placement |
| 286 | [Epic Sword Battle! Fight in Arena](https://www.crazygames.com/game/epic-sword-battle-fight-in-arena) | CrazyGames | 19.2s | Sword fighters pivot around opponents with debris and dramatic scale |
| 287 | [Steez](https://www.crazygames.com/game/steez-gag) | CrazyGames | 12.6s | Skier extends and bends during aerial turns and rail grinding |
| 288 | [Escape Evil Granny!](https://www.crazygames.com/game/escape-evil-granny-viz) | CrazyGames | 13.2s | Small avatar hops between oversized room obstacles |
| 289 | [Crazy Flips 3D](https://www.crazygames.com/game/crazy-flips-3d) | CrazyGames | 20.0s | Flipping body changes tuck and extension before landing targets |
| 290 | [Totally Legal Driving](https://www.crazygames.com/game/totally-legal-driving) | CrazyGames | 19.1s | Car tilt, lateral drift streaks and rank typography reinforce style |
| 291 | [Beach Soccer Championship](https://www.crazygames.com/game/beach-soccer-championship) | CrazyGames | 12.1s | Players kick, leap and goalkeeper stretches horizontally across goal |
| 292 | [Mergest Kingdom](https://www.crazygames.com/game/mergest-kingdom) | CrazyGames | 10.0s | Merge pieces gather into upgraded objects with sparkles |
| 293 | [BodyCamera Shooter](https://www.crazygames.com/game/bodycamera-shooter) | CrazyGames | 13.3s | Wide-angle camera framing and smoke evoke physical weapon combat |
| 294 | [State Connect](https://www.crazygames.com/game/state-connect) | CrazyGames | 13.1s | Routes grow between map nodes while locked regions stay subdued |
| 295 | [Mahjongg Solitaire](https://www.crazygames.com/game/mahjongg-solitaire) | CrazyGames | 8.0s | Stacked tile layers become uncovered through pair removal |
| 296 | [Fortress Front](https://www.crazygames.com/game/fortress-front-znc) | CrazyGames | 12.5s | Units converge and debris marks attacks across varied maps |
| 297 | [Butterfly Shimai](https://www.crazygames.com/game/butterfly-shimai) | CrazyGames | 9.5s | Butterfly tile links change board occupancy against ornamental backdrop |
| 298 | [Bubble Blast](https://www.crazygames.com/game/bubble-blast-pwd) | CrazyGames | 10.5s | Bubble clusters fall away and star reward appears |
| 299 | [The MachinEGG](https://www.crazygames.com/game/the-machinegg) | CrazyGames | 19.9s | Pixel chicken and egg machinery staged through progression reveals |
| 300 | [+1 Speed - Monkey Parkour Obby](https://www.crazygames.com/game/1-speed---monkey-parkour-obby) | CrazyGames | 4.6s | Monkey avatar jumps across distinct obstacle surfaces |
