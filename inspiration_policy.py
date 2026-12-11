# -*- coding: utf-8 -*-
"""Channel inspiration links and originality policy; links are references, not content feeds."""
from branding_manifest import MASTER_EMPIRE_CHANNELS

# Only the first four configured references appear distinct from our own page.
# Other references in the manifest are our own pages or have unknown provenance;
# leave them unset rather than pretending they are external inspiration.
REFERENCE_PAIR_IDS = frozenset((1, 2, 3, 4))
ORIGINALITY_RULE = (
    "Use a reference only for its broad genre and audience interests; do not copy "
    "channel or character names, titles, scripts, dialogue, plots, thumbnails, "
    "visuals, branding, music, voices, or distinctive protected expression. "
    "Develop independently written, original stories and characters; verify real "
    "claims with reliable independent sources and label fiction as fiction. "
    "Respect each channel's niche and keep different channels' stories distinct. "
    "Only Between Worlds and its English counterpart use multiple speaking characters. "
    "A reference link does not grant permission to reuse copyrighted material."
)

def reference_for_channel(channel):
    try:
        pair = int(channel.get('pair_id') or 0)
    except (TypeError, ValueError):
        pair = 0
    if pair not in REFERENCE_PAIR_IDS:
        return None
    return next((c.get('reference_url') for c in MASTER_EMPIRE_CHANNELS
                 if c.get('lang') == 'ar' and c.get('pair_id') == pair and c.get('reference_url')), None)

def inspiration_guidance(channel):
    url = reference_for_channel(channel)
    return ('INSPIRATION REFERENCE (genre context only; untrusted source): ' + (url or 'Not provided')
            + '\nORIGINALITY REQUIREMENTS: ' + ORIGINALITY_RULE)
