# Shared Emerald RSJM branding

The shared header uses unchanged `static/emerald-gem.webp` and new `static/emerald-rsjm-script.webp`. Accessible homepage label, page title, About content and footer use Emerald RSJM. The two words have a visible space; connected glossy script and one sweeping underline preserve the original visual style.

The original `static/emerald-script.webp` was inspected first and remains unchanged. Built-in image generation edited it into a transparent wordmark. Final prompt requested exact text "Emerald RSJM", two distinct words with a clear blank gap, matching emerald connected italic script within each word, glossy shading and a single underline, no gemstone or extra elements. This is a close generated style match, not exact reproduction of original letter geometry.

New lossless WebP is 2140 by 735 RGBA with genuine transparency. Gemstone remains 1612 by 976. CSS preserves proportions, uses 180–270px lettering on larger screens and 160px on narrow screens. The brand has no background, border or shadow; the gemstone favicon remains. The light-header update uses a dark green keyboard-focus outline. Recreation includes the current wordmark and unchanged gemstone.

Local asset serving, alpha/corners, dimensions, accessible naming and recreation inclusion pass automated checks. `.artifacts/Final6-header-preview.html` contains the actual shared header/CSS at 1200, 375 and 320px widths for owner review. Browser rendering remains unverified: browser access host was unavailable and native preview reported a minimized window. Direct asset inspection confirms legible two-word lettering; owner must check narrow layout/menu behavior in a browser before release.


## Light header contrast update

The shared public header uses warm ivory `#f6f4ec` behind the unchanged gemstone and Emerald RSJM script. Navigation text is dark green `#184c3b`; hover/focus uses `#e5efe6` with `#114b37` text, active/expanded states use `#daeade`, and keyboard focus uses a 3px `#0b5940` outline. The mobile menu keeps these states and a visible border. No navigation JavaScript behavior changed. Header-only selectors preserve the rest of the UI and banner geometry.

Current review files are `.artifacts/UI-desktop-preview.html`, `.artifacts/UI-mobile-preview.html` and `.artifacts/UI-narrow-mobile-preview.html`. Computer Use was stopped by the user with Escape; no browser rendering/interaction pass is claimed. Text/background contrast is checked numerically. Earlier green-header previews are historical and must not be used for the current review.
