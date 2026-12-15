FoulBrood Engine v1.0 for Windows (64-bit)
Swarm Global. Hive Local.

A Hive engine for the base game with the Mosquito, Ladybug and Pillbug, with its own opening book.
It speaks the Universal Hive Protocol (UHP), so it works in any UHP program, such as the FoulBrood app
or MzingaViewer.

WHAT IS IN THIS FOLDER
  foulbrood-engine.exe   the engine
  foulbrood-net.txt      its evaluation net
  foulbrood-policy.txt   its move-ordering net
  foulbrood-book.txt     its opening book
Keep the four files together in one folder: the engine reads the other three from beside itself.

FIRST RUN
The engine is not signed, so Windows may warn about it. Before extracting the zip, right-click it,
choose Properties, tick "Unblock" and click OK. If a "Windows protected your PC" box still appears,
click "More info", then "Run anyway".

ADDING IT TO A HIVE PROGRAM
Point your UHP program at foulbrood-engine.exe. It names itself "FoulBrood Engine v1.0" and supports
the Threads and HashMB options. It uses all the threads your PC has unless told otherwise.

Source and license (MIT): https://github.com/georgeyanceyjr-hash/foulbrood-engine
It plays on hivegame.com as the bot HotFrass.
