# knowledge/motion.md — motion DESIGN (spec it so frontend can build it)

Motion is a designed, named deliverable — or an explicit "none." Never a silent omission when
the design calls for it.

Motion tokens (spec these): durations (fast 120-160ms micro, base 200-260ms, slow 320-420ms
orchestrated); easings (ease-out entrances, ease-in exits, spring for physical/playful);
distances (small translate 4-12px). Reference tokens, never magic numbers.

Where motion serves (pick ONE signature moment, keep the rest subtle): page-load orchestration
(staggered hero reveal, once, fast); scroll-reveal (subtle fade+rise, once); micro-interactions
(hover/press/focus 120-160ms); skeleton->content crossfade; list add/remove; optimistic feedback.
One orchestrated moment > scattered effects; excess motion is itself an AI tell.

In the spec, for each motion: name it, give the property (transform/opacity only — see
frontend-agent for why), the token durations/easing, the trigger, and the reduced-motion
fallback (fade or none). Implementation pitfalls (exit animations, hydration flash) are handled
by frontend-agent — design just specifies intent + tokens + reduced-motion.
