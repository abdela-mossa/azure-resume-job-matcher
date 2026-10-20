# Homepage campus illustration

The user supplied and approved `Graduates celebrate on college steps5.png` on
20 October 2026. It replaces the earlier campus illustrations and shows five
graduates, with the approved Black African male graduate second from the left
looking at the camera, and a hijabi graduate raising her right hand toward a tossed
cap while the man holds her left hand, green lawn and a wider building view.

This is an AI-generated illustration, not an actual college photograph. Lettering
in the scene does not establish college affiliation or endorsement. No college
affiliation or endorsement is implied, and no CIBC photograph was used. The visible
caption is intentionally concise: "AI-generated campus illustration". Full provenance
and this no-endorsement explanation are retained here.

The source is unchanged outside the repository. Existing Sharp tooling produced
full-frame WebP variants at quality 82, effort 6; no runtime dependency was added.

| Asset | Dimensions | Bytes |
|---|---|---|
| Supplied PNG | 1983 x 793 | 2,642,792 |
| `static/graduates-campus.webp` | 1600 x 640 | 222,218 |
| `static/graduates-campus-small.webp` | 600 x 240 | 53,048 |

These are approximately 91.6% and 98.0% smaller than the source. Neither encoded
asset is cropped. Responsive srcset/sizes and explicit dimensions support efficient
loading. The hero image loads eagerly with high fetch priority.

Desktop allocates 32% to text and 68% to the image, which fills its region to the
right edge with cover sizing and no letterboxing. Centred horizontal placement
and 70% vertical positioning favour the centrally grouped graduates and lawn.
Some outer building/sky may be cropped as the viewport ratio changes; proportions
are preserved and no text panel covers faces. Typical desktop minimum height is
380-450px; content can expand if needed. At the user's request, the caption uses a very small 6px size, dark text on solid
white at the image bottom-right with a 2px inset and minimal padding. Contrast is
preserved, but the small size makes it difficult to read. The fuller provenance
and no-endorsement explanation remain in this document.

At 1000 CSS pixels or below, the full-frame image and text stack, without fixed
image height or cover cropping. The CTA still targets the single upload section;
validation notices, navigation and upload behaviour are unchanged.

No browser was exposed for actual desktop/mobile layout, crop, menu or scroll
verification. Those checks remain necessary locally, particularly at unusual
viewport ratios or zoom levels. Static checks cannot guarantee rendered framing.

The approved banner now lives in `templates/_graduate_banner.html` and appears once
below navigation on every public page. Its CTA uses the homepage upload anchor,
including from other pages. The banner uses an H1 on Home and an H2 elsewhere so
other public pages retain their own main heading.
