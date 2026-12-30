"""The logo as SVG, and as terminal art: each row is its characters, their colours and their background colours."""
SVG = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><path d="M6 40V45H12.9Q14.5 45 14.5 46.6V48.0a2.5 2.5 0 0 0 5 0V46.6Q19.5 45 21.1 45H37.65Q39.25 45 39.25 46.6V53.25a2.75 2.75 0 0 0 5.5 0V46.6Q44.75 45 46.35 45H47.9Q49.5 45 49.5 46.6V47.0a2.0 2.0 0 0 0 4 0V46.6Q53.5 45 55.1 45H58V40Z" fill="#d3213c"/><path d="M1 40a31 31 0 0 1 62 0a3 3 0 0 1-3 3H4a3 3 0 0 1-3-3z" fill="#f47230"/><path d="M5.5 40a26.5 26.5 0 0 1 53 0z" fill="#fff3e2"/><path d="M24.50 36.61L9.23 36.15A23 23 0 0 1 12.64 26.98Z" fill="#d3213c" stroke="#d3213c" stroke-width="2" stroke-linejoin="round"/><path d="M27.43 32.83L15.16 23.73A23 23 0 0 1 23.19 18.16Z" fill="#d3213c" stroke="#d3213c" stroke-width="2" stroke-linejoin="round"/><path d="M32.00 31.40L27.11 16.93A23 23 0 0 1 36.89 16.93Z" fill="#d3213c" stroke="#d3213c" stroke-width="2" stroke-linejoin="round"/><path d="M36.57 32.83L40.81 18.16A23 23 0 0 1 48.84 23.73Z" fill="#d3213c" stroke="#d3213c" stroke-width="2" stroke-linejoin="round"/><path d="M39.50 36.61L51.36 26.98A23 23 0 0 1 54.77 36.15Z" fill="#d3213c" stroke="#d3213c" stroke-width="2" stroke-linejoin="round"/><path d="M29.95 37.40L44.31 23.24L34.05 40.60Z" fill="#fac850" stroke="#a3142c" stroke-width="1.6" stroke-linejoin="round" paint-order="stroke"/><circle cx="32" cy="39" r="4.2" fill="#fac850" stroke="#a3142c" stroke-width="1.6"/></svg>'''

COLOURS = {"a": (244, 114, 48), "b": (245, 129, 69), "c": (249, 174, 131), "d": (239, 161, 158), "e": (220, 78, 96), "f": (247, 197, 180), "g": (211, 33, 60), "h": (252, 231, 216), "i": (230, 126, 133), "j": (224, 94, 108), "k": (215, 54, 76), "l": (244, 172, 77), "m": (245, 180, 148), "n": (248, 193, 86), "o": (229, 111, 69), "p": (235, 142, 104), "q": (236, 150, 136), "r": (232, 126, 89), "s": (232, 84, 52)}
TERMINAL = [
    ("      ▗▄▄▟▗▄▄▜▙▄▄▖      ", "......aaaaabbaaaaa......", "..........aaaa.........."),
    ("    ▄▗▄▄▄▜▄▄▄▄▗▄▄▄▜▄    ", "....aacdefgggghedcaa....", ".....aabchdiidfcbaa....."),
    ("  ▄▗▗▗▟▗▗▙▜▗▗▗▟▗▄▗▜▜▜▄  ", "..aahggggjkggfjklbmbaa..", "...abmigghfggkhgkngha..."),
    (" ▟▗▟▄▄▄▜▗▙▚▜▗▚▗▟▄▄▄▄▙▜▙ ", ".aafgefgggfggelnjfegfaa.", "..aaffkiggeggfkoleffaa.."),
    ("▗▗▐▟▗▗▙▄▟▄▙▙▟▄▗▄▄▟▗▗▙▐▗▖", "aaheggggeigppnqeggggebaa", ".abhgggidgeggrnciggghha."),
    ("▐▗▙▄▄▄▄▄▄▄▐▗▗▐▄▄▄▄▄▄▄▟▗▌", "aafiiiiiiinnnpiiiiiiifaa", ".ahgggggggpnnngggggggha."),
    ("▝▀▜▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▛▀▘", "aasggggggggggggggggggsaa", "...aaaaaaaallaaaaaaaa..."),
    ("     ▝▗▘      ▐▗▗ ▝▀    ", ".....ggg......ggg.gg....", "......g........gg......."),
    ("              ▝▗▛       ", "..............ggg.......", "...............g........"),
]
