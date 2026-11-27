# Review packet: zenodo_4501987

- cid: zenodo:4501987 | family: nirx | census format: nirx | device: NIRx | licence: CC-BY-4.0 | census hours 4.61 | census participants 2
- BIDS tree: <NEMAR_WORKSPACE>
- converter snapshot: <NEMAR_WORKSPACE> (commit ee5138b20f)
- dataset config: <NEMAR_WORKSPACE>

## Gate report
```json
{
 "id": "zenodo_4501987",
 "validator": {
  "rc": 0,
  "errors": 0,
  "warnings": 208,
  "codes": {
   "warning:SIDECAR_KEY_RECOMMENDED": 152,
   "warning:JSON_KEY_RECOMMENDED": 55,
   "warning:TOO_FEW_AUTHORS": 1
  },
  "schema": "1.2.7",
  "validator": null
 },
 "roundtrip": {
  "n": 8,
  "ok": 8,
  "data_exact": 8,
  "n_times_ok": 8,
  "time_equal": 8,
  "mne_ok": 8
 },
 "events": {
  "expected": 1770,
  "tsv": 1770,
  "src_stim_rows": 1770,
  "duplicate_rows": 0,
  "placeholder_rows": 0,
  "from_source_events_tsv": 0
 },
 "warnings": [],
 "privacy": {
  "n_files": 50,
  "findings": 0,
  "kinds": {},
  "tokens_checked": 0
 },
 "files": 50,
 "bytes": 47067767,
 "subjects": 4,
 "hours": 4.61,
 "verdict": "GATE_OK",
 "reasons": []
}
```
## Conversion report summary
- selected format nirx; formats seen {'nirx': 8, 'duplicates_by_fingerprint': 0}; selected 8; ok 8; fail 0; subjects 4 (census measured 2); hours 4.61; subject rules {'regex': 8}
- errors: 0
- first and last recordings (of 8):
  - {"bids": "sub-01/ses-1/nirs/sub-01_ses-1_task-BCI_run-1_nirs.snirf", "n_times_src": 8891, "n_times_out": 8891, "n_ch_src": 96, "data_exact": true, "time_equal": true, "events_src": 328, "events_tsv": 328, "events_from": "reader_stim", "fs": 3.47222, "duration_s": 2560.61, "pos_dim": 0, "mne_ok": true, "notes": ["NIRx export: events from hdr; positions (probeInfo.mat) not converted", "1 trailing line(s) with another column count (end marker) dropped from .wl files"], "types": {"NIRSCWAMPLITUDE": 96}}
  - {"bids": "sub-04/ses-1/nirs/sub-04_ses-1_task-BCI_run-1_nirs.snirf", "n_times_src": 1550, "n_times_out": 1550, "n_ch_src": 96, "data_exact": true, "time_equal": true, "events_src": 82, "events_tsv": 82, "events_from": "reader_stim", "fs": 3.47222, "duration_s": 446.4, "pos_dim": 0, "mne_ok": true, "notes": ["NIRx export: events from hdr; positions (probeInfo.mat) not converted", "1 trailing line(s) with another column count (end marker) dropped from .wl files"], "types": {"NIRSCWAMPLITUDE": 96}}
  - {"bids": "sub-04/ses-2/nirs/sub-04_ses-2_task-BCI_run-1_nirs.snirf", "n_times_src": 1166, "n_times_out": 1166, "n_ch_src": 96, "data_exact": true, "time_equal": true, "events_src": 15, "events_tsv": 15, "events_from": "reader_stim", "fs": 3.47222, "duration_s": 335.808, "pos_dim": 0, "mne_ok": true, "notes": ["NIRx export: events from hdr; positions (probeInfo.mat) not converted", "1 trailing line(s) with another column count (end marker) dropped from .wl files"], "types": {"NIRSCWAMPLITUDE": 96}}
  - {"bids": "sub-17/ses-1/nirs/sub-17_ses-1_task-BCI_run-1_nirs.snirf", "n_times_src": 16060, "n_times_out": 16060, "n_ch_src": 96, "data_exact": true, "time_equal": true, "events_src": 329, "events_tsv": 329, "events_from": "reader_stim", "fs": 3.47222, "duration_s": 4625.28, "pos_dim": 0, "mne_ok": true, "notes": ["NIRx export: events from hdr; positions (probeInfo.mat) not converted", "1 trailing line(s) with another column count (end marker) dropped from .wl files"], "types": {"NIRSCWAMPLITUDE": 96}}
  - {"bids": "sub-17/ses-2/nirs/sub-17_ses-2_task-BCI_run-1_nirs.snirf", "n_times_src": 5221, "n_times_out": 5221, "n_ch_src": 96, "data_exact": true, "time_equal": true, "events_src": 246, "events_tsv": 246, "events_from": "reader_stim", "fs": 3.47222, "duration_s": 1503.65, "pos_dim": 0, "mne_ok": true, "notes": ["NIRx export: events from hdr; positions (probeInfo.mat) not converted", "1 trailing line(s) with another column count (end marker) dropped from .wl files"], "types": {"NIRSCWAMPLITUDE": 96}}
- aggregates over recordings: {'data_exact': 8, 'time_equal': 8, 'mne_ok': 8, 'optodes_differ_from_first_run': 0, 'pos_dim_0': 8, 'events_from_reader_stim': 8}

## Tree (top level + first subject; tree total 50 files)
- README
- code
- dataset_description.json
- participants.json
- participants.tsv
- sub-01
- sub-04
- sub-09
- sub-17
- task-BCI_events.json
- sub-01/ses-1/nirs/sub-01_ses-1_coordsystem.json
- sub-01/ses-1/nirs/sub-01_ses-1_task-BCI_run-1_events.tsv
- sub-01/ses-1/nirs/sub-01_ses-1_task-BCI_run-1_nirs.snirf
- sub-01/ses-1/nirs/sub-01_ses-1_task-BCI_run-1_nirs.json
- sub-01/ses-1/nirs/sub-01_ses-1_optodes.tsv
- sub-01/ses-1/nirs/sub-01_ses-1_task-BCI_run-1_channels.tsv

## dataset_description.json
```
{
  "Name": "A Dataset of neurophysiological measurements of patients with completely locked-In syndrome (fNIRS)",
  "BIDSVersion": "1.10.0",
  "DatasetType": "raw",
  "License": "CC-BY-4.0",
  "Authors": [
    "Chaudhary, Ujwal"
  ],
  "ReferencesAndLinks": [
    "https://doi.org/10.5281/zenodo.4501988",
    "https://zenodo.org/record/4501987"
  ],
  "GeneratedBy": [
    {
      "Name": "fnirs_bids converter (ieeg-discovery-agent, scripts/fnirs_bids)",
      "Version": "ee5138b20f",
      "CodeURL": "https://github.com/bruAristimunha/ieeg-discovery-agent/tree/fnirs-bids/scripts/fnirs_bids",
      "Description": "Conversion of the public release to BIDS-NIRS for a private NEMAR copy"
    }
  ],
  "SourceDatasets": [
    {
      "DOI": "doi:10.5281/zenodo.4501988",
      "URL": "https://zenodo.org/record/4501987"
    }
  ],
  "HowToAcknowledge": "Please cite the original data release (see SourceDatasets)."
}

```
## participants.tsv
```
participant_id
sub-01
sub-04
sub-09
sub-17

```
## participants.json
```
{
  "participant_id": {
    "Description": "BIDS subject label (source code kept when it is a plain code; otherwise replaced by p### to avoid identifying names)"
  }
}

```
## README
```
# A Dataset of neurophysiological measurements of patients with completely locked-In syndrome (fNIRS)

Private NEMAR copy of a public fNIRS data release, converted to BIDS-NIRS (BIDS 1.10, SNIRF). It is not for publication by this deposit; please obtain and cite the original release.

## Original description (repository metadata, shortened)

The dataset used for the psychophysiological assessment of four patients with amyotrophic lateral sclerosis (ALS) at advanced stages of the diseases with no means of communication, referred to as complete locked-in syndrome (CLIS). These datasets contain electroencephalogram (EEG), [...]

## Source

- Repository: zenodo (zenodo:4501987)
- Dataset DOI: https://doi.org/10.5281/zenodo.4501988
- URL: https://zenodo.org/record/4501987
- Creators (repository metadata): Chaudhary, Ujwal
- Publication year: 2021
- Licence stated by the source: CC-BY-4.0 (https://creativecommons.org/licenses/by/4.0/legalcode)
- Candidate paper (census link possible, not confirmed): doi:10.1016/j.clinph.2021.01.013 (Neurophysiological aspects of the completely locked-in syndrome in patients with advanced amyotrophic lateral sclerosis)

## Contents of this copy

- Recordings converted: 8 of 8 selected (nirx files in the release); subjects: 4; total duration: 4.61 h.
- fNIRS recording files found by the census, by format: {'nirx': 8}. Only the nirx files were converted.
- Other files in the release, not converted (file type: count, from the census inventory): {'eeg': 42, 'vhdr': 42, 'vmrk': 42, 'mat': 30, 'ds_store': 27, 'nosatflags_wl2': 7, 'nosatflags_wl1': 7, 'pdf': 4}. They stay available from the source repository.
- Tasks (BIDS task labels): BCI.
- Device (census): NIRx.
- Wavelengths (census, nm): 760; 850.
- Signal type (census): raw CW intensity (NIRx .wl1/.wl2).
- BIDS channel types in the converted files (channel count over all runs): {'NIRSCWAMPLITUDE': 768}. channels.tsv units are n/a unless the SNIRF file states a dataUnit.

## Participants

- participants.tsv lists the 4 converted subjects. No per-subject demographic table was found in the release, so only participant_id is given.
- Census value, population: clinical: amyotrophic lateral sclerosis (source: metadata text).

## Conversion

- NIRx exports (.hdr + .wl1/.wl2) were written to SNIRF 1.1: channels are the S-D-Mask pairs in S-D-Key order, time = sample index / SamplingRate, events from the header marker table (or .evt file); durations are n/a.
- Subject labels: plain source codes are kept; other source codes (names, initials, dates in folder names) are replaced by p###. The source-file -> BIDS mapping is kept by the depositor and not included.
- No signal was filtered, resampled, cropped or rescaled. The conversion was checked by re-reading every output SNIRF and comparing samples, time vector and channel list with the source file (all equal), and by counting events independently in the source.
- 8 of 8 converted files open with mne.io.read_raw_snirf (MNE-Python).
- Original files are not included under sourcedata/ in this copy (they keep acquisition dates and source folder names that this copy removes); they remain available from the source repository.
- Notes from the readers: 1 trailing line(s) with another column count (end marker) dropped from .wl files; NIRx export: events from hdr; positions (probeInfo.mat) not converted.

## Optode positions

- The converted recording files carry no optode positions. Probe layouts or positions kept in other files of the release (for example probeInfo.mat or layout files) are not converted; optodes.tsv lists the optodes with n/a coordinates.
- Census position class: (c) 2D layout only.

## Events

- 1770 events over all runs, one events.tsv per run with events; trial_type is the stimulus name in the source file.
- Condition labels found by the census: 1; 10; 11; 15; 2; 4; 5; 6; 8; 9; 14; 12.

## Known gaps

- no associated paper identified.
- every NIRStar .wl1/.wl2 file ends with one extra line holding the single value -1.000000e+00 (end-of-recording trailer, not a sample); it is not converted.
- nosatflags_wl*, .dat, .avg (NIRStar derived files) next to some recordings are not converted.
- EEG and other modalities in the patient archives are outside this fNIRS conversion.
- BCI folder layout D<k>/NIRS/S<m>: D taken as session (day), S as run; their meaning is not stated beyond the folder names.


```
## sample sub-01/ses-1/nirs/sub-01_ses-1_task-BCI_run-1_nirs.json
```
{
  "TaskName": "BCI",
  "SamplingFrequency": 3.47222,
  "NIRSChannelCount": 96,
  "NIRSSourceOptodeCount": 16,
  "NIRSDetectorOptodeCount": 16,
  "RecordingDuration": 2560.61,
  "RecordingType": "continuous",
  "Manufacturer": "NIRx Medizintechnik GmbH",
  "ManufacturersModelName": "NIRSport 8x8 Tandem"
}

```
## sample sub-01/ses-1/nirs/sub-01_ses-1_task-BCI_run-1_channels.tsv
```
name	type	source	detector	wavelength_nominal	units	status
S1_D1 760	NIRSCWAMPLITUDE	S1	D1	760.0	n/a	good
S1_D1 850	NIRSCWAMPLITUDE	S1	D1	850.0	n/a	good
S1_D3 760	NIRSCWAMPLITUDE	S1	D3	760.0	n/a	bad
S1_D3 850	NIRSCWAMPLITUDE	S1	D3	850.0	n/a	bad
S2_D1 760	NIRSCWAMPLITUDE	S2	D1	760.0	n/a	good
S2_D1 850	NIRSCWAMPLITUDE	S2	D1	850.0	n/a	good
S2_D2 760	NIRSCWAMPLITUDE	S2	D2	760.0	n/a	good
S2_D2 850	NIRSCWAMPLITUDE	S2	D2	850.0	n/a	good
S2_D4 760	NIRSCWAMPLITUDE	S2	D4	760.0	n/a	good
S2_D4 850	NIRSCWAMPLITUDE	S2	D4	850.0	n/a	good
S3_D1 760	NIRSCWAMPLITUDE	S3	D1	760.0	n/a	good
S3_D1 850	NIRSCWAMPLITUDE	S3	D1	850.0	n/a	good
S3_D3 760	NIRSCWAMPLITUDE	S3	D3	760.0	n/a	good
S3_D3 850	NIRSCWAMPLITUDE	S3	D3	850.0	n/a	good
S3_D4 760	NIRSCWAMPLITUDE	S3	D4	760.0	n/a	good
S3_D4 850	NIRSCWAMPLITUDE	S3	D4	850.0	n/a	good
S3_D5 760	NIRSCWAMPLITUDE	S3	D5	760.0	n/a	good
S3_D5 850	NIRSCWAMPLITUDE	S3	D5	850.0	n/a	good
S4_D2 760	NIRSCWAMPLITUDE	S4	D2	760.0	n/a	good
S4_D2 850	NIRSCWAMPLITUDE	S4	D2	850.0	n/a	good
S4_D4 760	NIRSCWAMPLITUDE	S4	D4	760.0	n/a	good
S4_D4 850	NIRSCWAMPLITUDE	S4	D4	850.0	n/a	good
S4_D6 760	NIRSCWAMPLITUDE	S4	D6	760.0	n/a	good
S4_D6 850	NIRSCWAMPLITUDE	S4	D6	850.0	n/a	good
S5_D3 760	NIRSCWAMPLITUDE	S5	D3	760.0	n/a	good
S5_D3 850	NIRSCWAMPLITUDE	S5	D3	850.0	n/a	good
S5_D5 760	NIRSCWAMPLITUDE	S5	D5	760.0	n/a	good
S5_D5 850	NIRSCWAMPLITUDE	S5	D5	850.0	n/a	good
S5_D7 760	NIRSCWAMPLITUDE	S5	D7	760.0	n/a	bad
S5_D7 850	NIRSCWAMPLITUDE	S5	D7	850.0	n/a	bad
S6_D4 760	NIRSCWAMPLITUDE	S6	D4	760.
```
## sample sub-01/ses-1/nirs/sub-01_ses-1_task-BCI_run-1_events.tsv
```
onset	duration	trial_type	value
26.20800168	n/a	9	1.0
36.57600234	n/a	11	1.0
41.76000267	n/a	6	1.0
45.79200293	n/a	8	1.0
55.87200358	n/a	2	1.0
56.73600363	n/a	10	1.0
62.20800398	n/a	5	1.0
66.24000424	n/a	4	1.0
76.32000488	n/a	1	1.0
77.18400494	n/a	10	1.0
82.36800527	n/a	5	1.0
86.68800555	n/a	4	1.0
96.76800619	n/a	1	1.0
97.63200625	n/a	10	1.0
102.8160066	n/a	5	1.0
107.1360069	n/a	4	1.0
117.5040075	n/a	1	1.0
118.3680076	n/a	11	1.0
123.5520079	n/a	6	1.0
126.4320081	n/a	8	1.0
136.8000088	n/a	2	1.0
137.6640088	n/a	10	1.0
142.8480091	n/a	5	1.0
148.6080095	n/a	4	1.0
158.6880102	n/a	1	1.0
159.5520102	n/a	10	1.0
165.0240106	n/a	5	1.0
169.0560108	n/a	4	1.0
179.4240115	n/a	1	1.0
180.2880115	n/a	10	1.0
185.4720119	n/a	5	1.0
187.488012	n/a	4	1.0
197.8560127	n/a	1	1.0
198.4320127	n/a	10	1.0
203.904013	n/a	5	1.0
206.4960132	n/a	4	1.0
216.8640139	n/a	1	1.0
217.7280139	n/a	11	1.0
222.9120143	n/a	6	1.0
225.2160144	n/a	8	1.0
235.2960151	n/a	2	1.0
236.1600151	n/a	11	1.0
241.6320155	n/a	6	1.0
245.6640157	n/a	8	1.0
255.7440164	n/a	2	1.0
256.6080164	n/a	10	1.0
261.7920168	n/a	5	1.0
263.8080169	n/a	4	1.0
274.1760175	n/a	1	1.0
275.0400176	n/a	11	1.0
280.2240179	n/a	6	1.0
285.4080183	n/a	8	1.0
295.4880189	n/a	2	1.0
296.352019	n/a	11	1.0
301.5360193	n/a	6	1.0
304.1280195	n/a	8	1.0
314.2080201	n/a	2	1.0
315.0720202	n/a	10	1.0
320.2560205	n/a	5	1.0
322.5600206	n/a	4	1.0
332.6400213	n/a	1	1.0
333.5040213	n/a	10	1.0
338.9760217	n/a	5	1.0
343.296022	n/a	4	1.0
353.3760226	n/a	1	1.0
354.2400227	n/a	11	1.0
359
```
## sample sub-01/ses-1/nirs/sub-01_ses-1_optodes.tsv
```
name	type	x	y	z	template_x	template_y	template_z
S1	source	n/a	n/a	n/a	n/a	n/a	n/a
S2	source	n/a	n/a	n/a	n/a	n/a	n/a
S3	source	n/a	n/a	n/a	n/a	n/a	n/a
S4	source	n/a	n/a	n/a	n/a	n/a	n/a
S5	source	n/a	n/a	n/a	n/a	n/a	n/a
S6	source	n/a	n/a	n/a	n/a	n/a	n/a
S7	source	n/a	n/a	n/a	n/a	n/a	n/a
S8	source	n/a	n/a	n/a	n/a	n/a	n/a
S9	source	n/a	n/a	n/a	n/a	n/a	n/a
S10	source	n/a	n/a	n/a	n/a	n/a	n/a
S11	source	n/a	n/a	n/a	n/a	n/a	n/a
S12	source	n/a	n/a	n/a	n/a	n/a	n/a
S13	source	n/a	n/a	n/a	n/a	n/a	n/a
S14	source	n/a	n/a	n/a	n/a	n/a	n/a
S15	source	n/a	n/a	n/a	n/a	n/a	n/a
S16	source	n/a	n/a	n/a	n/a	n/a	n/a
D1	detector	n/a	n/a	n/a	n/a	n/a	n/a
D2	detector	n/a	n/a	n/a	n/a	n/a	n/a
D3	detector	n/a	n/a	n/a	n/a	n/a	n/a
D4	detector	n/a	n/a	n/a	n/a	n/a	n/a
D5	detector	n/a	n/a	n/a	n/a	n/a	n/a
D6	detector	n/a	n/a	n/a	n/a	n/a	n/a
D7	detector	n/a	n/a	n/a	n/a	n/a	n/a
D8	detector	n/a	n/a	n/a	n/a	n/a	n/a
D9	detector	n/a	n/a	n/a	n/a	n/a	n/a
D10	detector	n/a	n/a	n/a	n/a	n/a	n/a
D11	detector	n/a	n/a	n/a	n/a	n/a	n/a
D12	detector	n/a	n/a	n/a	n/a	n/a	n/a
D13	detector	n/a	n/a	n/a	n/a	n/a	n/a
D14	detector	n/a	n/a	n/a	n/a	n/a	n/a
D15	detector	n/a	n/a	n/a	n/a	n/a	n/a
D16	detector	n/a	n/a	n/a	n/a	n/a	n/a

```
## sample sub-01/ses-1/nirs/sub-01_ses-1_coordsystem.json
```
{
  "NIRSCoordinateSystem": "Other",
  "NIRSCoordinateUnits": "n/a",
  "NIRSCoordinateSystemDescription": "The source file stores no optode positions; optodes.tsv coordinates are n/a."
}

```
