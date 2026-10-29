# George Brown campus banner composite

Updated October 28, 2026 for the requested campus-background replacement. The supplied real-campus reference is `C:/Users/abdel/Downloads/george-brown-campus-entrance.webp`; the previously approved graduates came from `static/graduates-campus.webp`. Both source files remain unchanged. Previous campus variants remain as historical assets but are no longer used by the shared banner or current recreation package.

Built-in image generation replaced the background. The prompt required preservation of the five graduates' identities, appearance, poses, clothes, hands, diploma, tossed cap, scale and arrangement; the real entrance, signs, blue windows, cylindrical tower, stairs and railings; proportional cropping with no stretching/invented architecture; and subtle lighting/shadow blending only. Direct inspection confirms the five-graduate arrangement, celebratory poses and recognizable entrance remain. This is an AI-assisted composite using a photograph reference, not an unedited campus photograph or a claim of pixel-identical preservation. No college endorsement is implied.

| Current asset | Dimensions | Bytes |
|---|---|---:|
| `static/graduates-george-brown.webp` | 1600 x 640 | 226638 |
| `static/graduates-george-brown-small.webp` | 600 x 240 | 50342 |

The generated 1983 x 793 composite was proportionally fitted to the existing 5:2 variants and encoded as WebP, quality 88. No runtime dependency was added. Explicit dimensions, responsive srcset, eager loading and high fetch priority remain. Alt text identifies the George Brown entrance. The visible caption identifies an AI-edited composite with a campus photo supplied by the owner; it does not claim that the graduates were physically photographed there.

The banner shell and text-panel surround are white to continue the white branding row. The former tinted shell and text-panel shadow are removed; photograph pixels remain unchanged. The banner remains a direct body child, full width, with 32% text/68% image on desktop and the existing reduced 254–300px minimum-height range. Existing responsive rules stack image/text at 1000px and below. Object fitting preserves proportions; banner geometry, heading rules and CTA behavior are unchanged. Recreation includes both current variants and this documentation.

Current header/banner previews are `.artifacts/Two-row-header-desktop.html`, `.artifacts/Two-row-header-mobile.html` and `.artifacts/Two-row-header-narrow-mobile.html`. They contain actual page HTML/CSS/assets/navigation JS, with native desktop sizing and 375/320px mobile frames. The local desktop preview was inspected; Computer Use then stopped because the Windows helper could not verify the current browser URL. Mobile interactions and final native viewport overflow remain unverified. The campus assets themselves are unchanged by this header-only revision.
