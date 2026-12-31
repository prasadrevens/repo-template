# knowledge/typography-color-layout.md — craft rules

Type: deliberate display+body pairing per product; scale with intentional line-heights (body
1.5-1.7, headings 1.1-1.25); reading measure ~65-75ch; text-wrap:balance on headings;
tabular-nums where numbers align.
Color: 4-6 tokens as CSS variables (hsl(var(--x))) so theming/dark mode is a token swap;
contrast >=4.5:1 body / 3:1 large+UI; state color never alone (pair icon/label).
Layout: structure encodes meaning (dividers/eyebrows/labels say something true); spacing on a
scale (4/8/12/16/24/32/48/64) — rhythm errors are the #1 AI tell after palette; section spacing
from one source (beware padding+margin stacking); grids positioned at the parent.
