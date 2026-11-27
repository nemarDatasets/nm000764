"""Complement private fNIRS deposits with the other modalities of their original release (EEG, physiology, motion).

Lane modal1108. The output of `build.py` is a COMPLETE new tree (the deposit's committed tree plus the new files), the input
of R6/l9/bin/correct_deposit.sh, which pushes it as one commit on top of origin/main after its own gates.

Modules
- basetree: materialise the committed tree of a deposit (hardlinks to its local annex objects, blobs written).
- anon: EDF/BDF header and BrainVision marker anonymisation following the deposit's date convention.
- writers: BIDS EEG (mne-bids; EDF/BrainVision copied, other sources written as BrainVision), physio, motion.
- sync: shared-trigger check between the new modality's events and the deposit's fNIRS events.
- text: README section, CHANGES entry, GeneratedBy entry.
- datasets: one module per work_id (source reader + mapping to the deposit's own subject/session/run labels).
"""
