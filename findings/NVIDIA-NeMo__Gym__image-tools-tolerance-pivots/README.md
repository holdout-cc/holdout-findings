# image_tools: color pivots reward calls whose tolerance or min_size changes the result

- Issue: [NVIDIA-NeMo/Gym#5058](https://github.com/NVIDIA-NeMo/Gym/issues/5058)
- Commit: [`4d82848`](https://github.com/NVIDIA-NeMo/Gym/tree/4d828481ca5d1c8fc2dcacb99fc8f278402a42da) (`4d828481ca5d1c8fc2dcacb99fc8f278402a42da`)
- Environment: image_tools pivots (`find_color_tool`, `count_objects_tool`)
- Pattern: arguments not compared, loose color threshold
- Severity: not yet rated
- Status (as of 2026-12-02): open; no fix PR yet

## Summary

For `find_color_tool` and `count_objects_tool`, `compute_argument_score` compares only the `color` argument with the demonstrated call and does not read `tolerance` or `min_size`, and the default binary reward threshold is 0.5. On a synthetic image (blue left half, red right half), the demonstrated blue `find_color_tool` call with `tolerance=60` matches half the image. The same color with `tolerance=255` selects the whole image, and a gray color with `tolerance=60` selects no pixels (argument score 0.749), yet both get reward 1.0. The demonstrated `count_objects_tool` call has no color, so changing `tolerance` and `min_size` changes the count from 1 to 0 and still gets reward 1.0. The README's tool-family table describes the color comparison as channel-wise closeness, the module header lists `tolerance` and `min_size` for this tool family, and the issue asks whether arguments that change the demonstrated action's result should affect the reward; it does not measure how often such calls occur in real trajectories. The repro calls the environment's own `verify()` and `execute_image_tool()`, with no model call.

## Files

- `repro.py`: the reproduction script, exactly as posted in the issue (posted as an unnamed snippet).
- `output.txt`: the output, as posted in the issue (at `4d82848`).

## Run

Run `python repro.py` from the repository root, with the repository's Python 3.13 dependencies installed. It makes no model call. The issue has the full context, the code links and the suggested fixes.
