"""One module per work_id: `convert(ctx)` writes the added files under ctx.tree and returns
{'modalities': [...], 'readme_section': str, 'readme_replace': [(old, new)], 'changes': str, 'proposed_name': str}.
Subject/session/run labels always come from the deposit (ctx.submap from its subject_map.tsv, ctx.runs from its
*_nirs.snirf files); nothing is guessed."""
