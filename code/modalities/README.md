# code/modalities

Converter used to add the EEG recordings of the original release to this copy (lane modal1108,
ieeg-discovery-agent commit 439e3f3de7, scripts/fnirs_modal). <modality>_report.json holds the per-recording numbers:
sampling rate and samples, channel types, units check (median absolute value and offset-free amplitudes in microvolts),
mains frequency from the spectrum, events, the shared-trigger check against the fNIRS events of the same run, and the
data-copy check. scripts/fnirs_modal is the converter; datasets/<source id>.py maps the release files to this copy's own
subject/session/run labels. The campaign paths module (paths.py) and the test suite are not included.
