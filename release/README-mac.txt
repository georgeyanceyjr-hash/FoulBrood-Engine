FoulBrood Engine v1.0 for Mac (Apple Silicon)
Swarm Global. Hive Local.

A Hive engine for the base game with the Mosquito, Ladybug and Pillbug, with its own opening book.
It speaks the Universal Hive Protocol (UHP), so it works in any UHP program, such as the FoulBrood app
or MzingaViewer.

WHAT IS IN THIS FOLDER
  foulbrood-engine       the engine
  foulbrood-net.txt      its evaluation net
  foulbrood-policy.txt   its move-ordering net
  foulbrood-book.txt     its opening book
Keep the four files together in one folder: the engine reads the other three from beside itself.

FIRST RUN
This engine is not from the App Store, so macOS blocks it the first time. To allow it, open Terminal
and run this once, with the path to this folder:
    xattr -dr com.apple.quarantine "/path/to/FoulBrood-Engine-v1.0-macOS-arm64"
(Or try to run it once, then allow it in System Settings > Privacy & Security.)

ADDING IT TO A HIVE PROGRAM
Point your UHP program at foulbrood-engine. It names itself "FoulBrood Engine v1.0" and supports
the Threads and HashMB options. It uses all the threads your Mac has unless told otherwise.

Source and license (MIT): https://github.com/georgeyanceyjr-hash/foulbrood-engine
It plays on hivegame.com as the bot HotFrass.
