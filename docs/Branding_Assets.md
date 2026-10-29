# Shared Emerald RSJM branding

The shared header uses `static/emerald-gem-original-green.webp` and `static/emerald-rsjm-original-green.webp`, restored to the original-reference emerald palette for the white background. Previous variants remain unchanged as source/history. Accessible homepage label, page title, About content and footer use Emerald RSJM. The two words have a visible space; connected glossy script and one sweeping underline preserve the original visual style.

The original `static/emerald-script.webp` was inspected first and remains unchanged. Built-in image generation edited it into a transparent wordmark. Final prompt requested exact text "Emerald RSJM", two distinct words with a clear blank gap, matching emerald connected italic script within each word, glossy shading and a single underline, no gemstone or extra elements. This is a close generated style match, not exact reproduction of original letter geometry.

The current wordmark is lossless WebP, 2138 by 735 RGBA with genuine transparency. The gemstone remains 1612 by 976. The compact two-row layout and image proportions are retained. The shared home link contains the wordmark first and gemstone immediately to its right, left-aligned together in a white branding row above a thin 1px gray divider. CSS preserves each image's intrinsic proportions. Gemstone width increases from 52 to 64px on desktop and 36 to 48px on narrow screens. Wordmark width is responsive (160–230px desktop, 140–180px narrow), with a bounded flex layout so the combined group can shrink without horizontal overflow.

## Navigation bar and continuous white background

The owner's TD screenshot and [reference page](https://www.td.com/ca/en/personal-banking) guide the full-width top navigation band. `#1a8000` is the practical visual match for the screenshot's darker green bar; exact screenshot-pixel sampling was unavailable. Existing How it works, About Us and Contact Us links are horizontally centered on desktop, with white text. The compact desktop bar is approximately 38px high, with 14px text; mobile retains a 44px menu target. Hover and active states use darker `#006b00`, underline and a visible active border. Keyboard focus uses a 3px white outline on green; the branding link uses a dark green outline on white.

The existing mobile disclosure button, controlled navigation ID, aria-expanded behavior, Escape handling and breakpoint remain. On narrow screens the button is centered in the green band and links open beneath it. Without JavaScript, ordinary links remain visible. The white branding row sits below navigation and is unaffected by menu expansion.

The campus-banner shell and text-panel background are white; the former tint and panel shadow are removed to join the surrounding white areas. The campus composite, graduates, reduced banner height, full width, wording, buttons and chat interface are unchanged. No bitmap edits or packaging allowlist changes are required: the same shared template, stylesheet and image assets are already included in recreation.

## Local review

Current self-contained previews are `.artifacts/Two-row-header-desktop.html`, `.artifacts/Two-row-header-mobile.html` and `.artifacts/Two-row-header-narrow-mobile.html`. They use actual rendered page HTML, CSS, image bytes and navigation JavaScript at the desktop browser viewport and in 375/320px mobile frames. Earlier ivory-header and green-header previews are historical. Final check results and any browser rendering limits are recorded with this revision's completion report.


Previous layout verification (before color restoration): 13 relevant page/presentation/branding tests passed. Shared markup/order checks passed across six public routes. Wordmark, gemstone, campus variants, banner template, navigation script, assistant files and homepage wording are unchanged against the prior commit. The current template/style and existing assets are included by recreation. Contrast is 5.08:1 for white on the selected green, 6.77:1 on hover/active green and 7.68:1 for the branding focus outline against white. Whitespace checks pass.

A local desktop preview was visually inspected in Chrome and showed the intended two-row order, larger gemstone and continuous white surround. The initial desktop review used a 1440px frame; its wrapper was then changed to follow the actual browser viewport. Computer Use stopped on reload because the Windows helper could not confidently verify the current URL. Final viewport-width overflow, mobile menu interaction, active/keyboard-focus rendering and real-device behavior remain unverified. Mobile HTML previews are provided for owner review; no deployment, commit or push was performed for this revision.

Latest sizing refinement reduces the wordmark, left-aligns the combined wordmark/gemstone group with responsive side padding, and adds a 1px gray divider below it. The larger gemstone sizes and original bitmap assets remain unchanged. Banner geometry, content and behavior are unchanged. Preview files have been refreshed; browser limitations described above remain unless separately verified.

Divider spacing refinement: a 12px white gap separates the branding-row divider from the campus banner, and a matching 1px gray line spans the bottom of the shared campus banner. This keeps the upper line visually separate from the building edge across desktop/mobile layouts. No image asset or content is changed.


## Original-reference emerald color and lower-divider spacing

The owner requested the original emerald colors now that branding sits on white. The original `D:/GBP/WIP/Resume Scanner/Emerald-logo.png` and `Emerald-logo-fontstyle.png` were inspected alongside the current transparent assets. Built-in image editing restored rich emerald-green bases, deep green facets/bevels and mint/turquoise glossy highlights, reducing the brighter neon/cyan appearance. The prompt constrained changes to color and preserved the existing two-word script, word space, underline, gem silhouette/proportions and transparency. This is an original-reference palette match, not a claim of pixel-identical source recovery. Both source reference images and the previous website variants remain untouched.

The current lossless RGBA files are `static/emerald-rsjm-original-green.webp` (2138 x 735) and `static/emerald-gem-original-green.webp` (1612 x 976). Header, favicon, tests and recreation allowlist use the new variants. The same compact sizing and left alignment remain. The wordmark is displayed without a color filter, using the mint-emerald tones matched to the supplied lettering reference.

The lower full-width divider is now positioned 12px below the banner edge, with white space in between. It is drawn outside the banner's layout box and reserves its own space below, preserving the photograph's framing and reduced height. The 12px upper gap remains. Previews are refreshed with current asset bytes and CSS; browser verification remains subject to the previously recorded Windows URL-detection limitation. No deployment, commit or push is performed by this local revision.


## Consistent green UI theme and reference-colored lettering

October 29 correction: the owner rejected the CSS-darkened result and supplied the original mint-emerald lettering reference again. The darkening filter is removed. The existing original-green wordmark asset now displays its unfiltered mint/emerald highlights, glossy finish and transparent edges. No bitmap regeneration, shape change or gemstone adjustment is made. The shared green UI/button palette remains unchanged.

The shared UI accent is `#1a8000`, hover/active green is `#006b00`, and soft green surfaces use `#eaf4e6`. Primary buttons, banner CTA, navigation, links, indicators and focus accents use the common tokens. Secondary/text buttons retain their outlined/light appearance; disabled and error states remain distinct. Typography uses one Segoe UI/Arial/sans-serif family across page text, navigation and form/action controls, with action weight 600. The image-based wordmark intentionally retains its approved script rather than becoming ordinary UI text. Existing header dimensions, dividers, campus image and application behavior are preserved.

J legibility refinement: built-in image editing adjusted the J between S and M with a distinct top cap, descending stem and rounded left hook. The existing mint-emerald glossy palette, two-word script and transparent background remain. The current wordmark is 2138 x 735; header dimensions, asset checks and review previews reflect it. The prior variant is retained privately at `.artifacts/wordmark-before-clear-J.webp`.
