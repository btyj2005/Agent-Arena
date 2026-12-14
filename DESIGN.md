# Agent Arena interface

The Arena is a tabletop rescue game in orbit. A visitor can follow two robots on matching boards, watch their turns, and compare their decisions at a glance. The same robots, crystals and exit sign appear on the overview, boards and in chat. The board is the primary visual. Model identity stays next to each name and simulated play is marked explicitly.

## Layout and type

Use the Streamlit sans-serif family with tabular numerals. Body text is 1 rem. Supporting labels run from .8 to .9 rem. Names use 1.2 rem, the page heading uses 2 rem and the overview title scales with the available width. Keep navigation in one line on desktop, with the learning pages grouped together. On narrow displays, move the links below the logo and Settings. Keep two equal boards together and place chat below them on narrower screens. Control and panel spacing uses 4, 8, 12, 16, 20, 24 and 32 px. Use 10 px control radii, 12 px map frames and 18 px panels.

## Color and illustration

Dark indigo space (#0d0e19) surrounds raised surfaces (#171928) with lavender-gray edges (#32354b). Text uses #f5f5ff and #b1b5cd. Periwinkle (#b69bff) identifies Alpha, a rounded robot with an antenna. Turquoise (#58e3d1) identifies Beta, an angular robot with pointed ears. Match the two in the HUD, chat, trails and charts. Gold crystals, orange warning tiles, steel barriers and a green exit pad have distinct silhouettes. Controls use a lilac fill and dark ink. Reserve red for rejected moves and lost energy.

## Motion and interaction

Use a 280 ms entrance when switching pages. Let the two robots float and blink independently in the home illustration. Keep navigation, pointer feedback and focus rings consistent across all six pages. The device preference or Settings → Reduce motion must disable travel and looping animations while preserving color and focus feedback.

The robots glide and settle on the next grid tile over 320 ms. Use a short scan ring, a bump for blocked moves, and a burst at collection or extraction. The path represents only recorded moves. Replay uses the selected turn's state and history. Hover and focus reveal tile information and emphasize navigation or controls. Use 140 ms feedback, a short 80 ms press, and reduced-motion alternatives. The demo supports adjustable speed. Live pacing follows the provider budget.
