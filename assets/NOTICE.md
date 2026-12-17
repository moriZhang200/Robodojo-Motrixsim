# RoboDojo assets

The source dataset is [RoboDojo-Benchmark/RoboDojo](https://huggingface.co/datasets/RoboDojo-Benchmark/RoboDojo/tree/7289160159f99f9a65d3dc56921b053e14676326/Assets), revision `7289160159f99f9a65d3dc56921b053e14676326`. The [dataset card](https://huggingface.co/datasets/RoboDojo-Benchmark/RoboDojo/blob/7289160159f99f9a65d3dc56921b053e14676326/README.md) identifies the license as [Apache 2.0](LICENSE-APACHE-2.0.txt).

This port selects the first three layouts of each ARX X5 task from the public layout set 0. It includes robot descriptions and meshes, task object geometry and metadata, room and surface materials, and support arm motion data. Original notices in the source files remain applicable.

The local conversion triangulates and simplifies meshes, exports OBJ and STL geometry, reconstructs collision shapes, converts and downsizes textures, extracts light parameters, and repacks support trajectories as NumPy arrays. The Mahjong approach path was adjusted for the local finger geometry. Task thumbnails are renders from this simulator.

The upstream task and reward source code is separately attributed to the RoboDojo Contributors under the [MIT license](../dojo_rules/LICENSE).
