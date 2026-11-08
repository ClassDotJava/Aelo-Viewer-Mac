# Transparent snapshot edges and black preview · 0.83

## Outer-frame pink border repair

The latest report concerns the outside of the whole image, separately from a halo around hair or clothing. The scene renderer initializes its deferred buffer with opaque diagnostic magenta. An uncovered pixel shared by both black/white passes has `white - black = 0`, which recovers alpha 1 and preserves that pink as foreground. The capture and final grade also inherited scissor/stencil clipping, and the grade destination was not initialized. Those are concrete ways for border pixels to survive. The precise trigger on the user's GPU still needs an in-world capture; the offscreen regression deliberately reproduces the clipped magenta frame.

Isolation now initializes the scene buffer to the current neutral matte (black for the live view/black pass, white for the white pass). Normal scene rendering, subject picking, shadows and reflection rendering retain their previous clear behavior. Capture disables inherited UI scissor/stencil tests for its lifetime and restores them afterward, including on failure. Both the temporary capture buffer and export target are initialized; final grading also disables clipping/culling and restores its clear-color state. No border crop, pink-color deletion or opaque black rectangle is applied. Legitimate pink clothing and decorations retain their color.

Three new production-source C++ fixture tests cover matte clear selection, clipping/viewport/clear-state restoration on abort and final RGBA coverage with a real pink foreground pixel. The offscreen WebGL2 image regression first detects **1,020 contaminated perimeter pixels** in a deliberately broken 256×256 capture. All perimeter pixels then pass in five repaired cases: 256×256, 1920×1080 without/with 4× MSAA, and 3840×2160 without/with 4× MSAA. It checks RGBA, PNG encode/decode, black/white composites, soft coverage and preservation of a pink foreground patch. This uses controlled geometry and browser PNG encoding, not the viewer's avatar renderer or PNG library. Production C++ paths are checked separately with native fixtures and SDK syntax checks.

Run the image regression with `node tests/snapshot_frame_gpu_083.cjs`; set `CHROME_BIN` if Chrome is elsewhere. Its report and illustrative fixture go into `build-work/snapshot-frame-check/`. The portable source tests run in the Mac workflow; the headless GPU regression is a separate local check. No native viewer build, installation, deployment or live payment was performed.

## Existing subject-edge and preview fixes

The live transparency view and the Export image preview now use black backdrops. The live isolation backdrop stays black through the HDR color grade, including lifted blacks and LUTs. The saved PNG keeps its alpha channel; the black preview is not baked into transparent pixels.

The transparent export grade now explicitly disables alpha blending. It writes straight RGB directly into the export target and restores the UI blend state afterward, including on failure. This prevents partially transparent hair and clothing edges from blending against uninitialized target colors.

Chromatic color displacement is allowed inside opaque parts of a cutout but cannot sample across the coverage edge. Empty pixels stay clear, and soft alpha is retained. Selection highlights, debug geometry, the live-preview helper and the build grid are also omitted from the black/white capture passes.

The shader source fingerprint now includes the tonemap shader, so the next build invalidates the old cached shader program automatically. The source changes are synchronized to the current Mac repository. These are native rendering changes and require a viewer rebuild. No viewer build or deployment was run here.

Validation includes four native C++ fixture checks for black/white mattes, black previews, blend-state restoration, selection-overlay exclusion and shader-cache invalidation. Headless WebGL2 pixel checks exercise the production tonemap shader body in all six post/gamma variants. Unprotected test edges show color fringing; protected edges remain neutral while alpha coverage and opaque interior effects remain unchanged. The fixtures cover black and deliberately colored hidden RGB and verify that lifted-black grading cannot recolor the black backdrop. Shader helpers for tone mapping and color conversion are controlled stubs in those pixel checks; they are not an in-world renderer test. Real Windows SDK syntax checks cover the modified C++ render units, and existing matte recovery/visibility tests are retained.
