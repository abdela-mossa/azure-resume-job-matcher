# Optional assistant presentation

The shared public layout includes a compact local-only assistant disclosure. It
states "Chat is not available yet." Send is disabled, Enter cannot submit, and
there is no form, endpoint, transport, logging, reply generation or browser storage.
Closing, minimising or leaving the page clears the text. Keyboard focus returns
to the launcher when closed; Escape closes it. Without JavaScript the widget stays
hidden rather than offering an inoperative control.

Functional chatbot integration is optional and requires a later budget decision.
No service, dependency or Final Azure architecture change is part of this UI work.
The $200 total lifecycle budget and maximum 30 deployed days remain unchanged.

The desktop banner target is 254–300px rather than 380–450px. Its height can grow
for text accessibility. Tablet images use a compact contained image; mobile remains
content-driven. Containment preserves faces and natural proportions and may expose
the surrounding banner background on wide screens. Main data content uses a
1,200px maximum including responsive padding; paragraphs retain existing line limits.

Verification: shared public-page markup, disabled/non-form controls, script asset
serving and a static no-transport/storage check are automated. Browser inventory
was empty in this session; rendered desktop/tablet/mobile layouts, JavaScript
interaction, keyboard behavior and zoom still need a manual browser check. Static
checks do not substitute for executing those interactions.
