# AliLauncher 2.81

AliLauncher, created and maintained by AliHashemYT.

## New

- **Settings, Game screen size:** Automatic, 1080p, 900p or 720p, for every game. It counts from the next start of a game. It writes
  `/data/ps4java/alilauncher-screen.ini`; Automatic removes that file.
- Automatic is 1920x1080, and 1280x720 when shaders are on (Iris) at the start of a game. It was 1600x900 with shaders before.

## What the PS4 showed with 2.80

- 26.4 works again on the Java of 2.78: it was played with Sodium, the controller mod and Complementary Reimagined in 1600x900, and closed normally.
- BSL stopped twice in 26.4, with its lowest profile. Once the PS4 had no memory left for the graphics: the shader pack was changed from Complementary to BSL
  while the game ran in 1920x1080. Once the game ended without an error a few seconds after the world opened, in 1600x900; the cause is not known.

The smaller size needs much less memory, which is against the first of the two. **BSL in 26.4 stays experimental.** Turn shaders on, then start the game
again, so that it begins in the smaller size; do not change from one pack to another while playing.

## Checks

On the PC: the launcher suites, the switch together with the code of the games that reads it, and the memory test for all four programs. Java and its
options in 26.x are those of 2.78. Not yet run on a PS4: 2.81 itself.
