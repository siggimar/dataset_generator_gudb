# This script documents edits made to source data 
# during the data-mining process.


# removed files (SND files + accompanying gsa and prv files):
[ # shared coordinate with other soundings (copied data)
    'gsa_dataset\\11 Sogn og Fjordane\CE218.SND', # removed
    'gsa_dataset\\11 Sogn og Fjordane\CE230.SND', # removed
    'gsa_dataset\\11 Sogn og Fjordane\CE612.SND', # removed
    'gsa_dataset\\09 Oppland\I218.SND', # kept
    'gsa_dataset\\09 Oppland\I230.SND', # kept
    'gsa_dataset\\09 Oppland\I612.SND' # kept
]

[ # coordinates outside Norway
    'gsa_dataset\\10 Hordaland\TP87.SND', # far away from Norway
    'gsa_dataset\\10 Hordaland\TR18.SND', # Sweden
    'gsa_dataset\\10 Hordaland\TR22.SND', # Sweden
    'gsa_dataset\\10 Hordaland\TR4.SND',  # Sweden
    'gsa_dataset\\10 Hordaland\TR6.SND'   # Sweden
]

[ # problematic soundings 
    'gsa_dataset\\04 Telemark\AG109.SND', # *1: long intervals with zero readings
    'gsa_dataset\\06 Østfold\B23.SND', # *1
    'gsa_dataset\\07 Oslo og Akershus\AG203.SND', # *1 
    'gsa_dataset\\07 Oslo og Akershus\I110.SND', # *2: no data
    'gsa_dataset\\10 Hordaland\E1322.SND', # *3: less than 2m of penetration
    'gsa_dataset\\13 Sør-Trøndelag\BO1.SND', # *2
    'gsa_dataset\\15 Nordland\MB1520-1.SND', # *4:sampling interval far from standard
    'gsa_dataset\\15 Nordland\MBA-1.SND', # *4:
    'gsa_dataset\\15 Nordland\MBA-2.SND', # *4:
    'gsa_dataset\\15 Nordland\MBA-3.SND', # *4:
    'gsa_dataset\\16 Troms\V5017.SND', # *4:
    'gsa_dataset\\16 Troms\V5023.SND', # *4:
    'gsa_dataset\\16 Troms\V5028.SND', # *4:
    'gsa_dataset\\16 Troms\V5034.SND', # *4:
    'gsa_dataset\\16 Troms\V5038.SND', # *4:
    'gsa_dataset\\16 Troms\V5039.SND', # *4:
    'gsa_dataset\\16 Troms\V5040.SND', # *4:
    'gsa_dataset\\16 Troms\V6030.SND', # *4:
    'gsa_dataset\\17 Finnmark\W13.SND', # #1 (cpt) and #4 (rps)
]

# changes made to files
[
    'gsa_dataset\\10 Hordaland\KP40.SND', # 1: last line removed (1.5m deeper than previous registration)
    'gsa_dataset\\10 Hordaland\O110.SND', # 2: data values in first CPTu line copied from second line
    'gsa_dataset\\16 Troms\FZ7064.SND',   # 1*
]