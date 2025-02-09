# dataset_generator_gudb
Scripts used to generate training data from copy of GUDB used to create classification and sensitivity screening models for the total sounding method.

## training set generator
The training datasets are generated as .json files for a desired depth interval of the penetration test.
Labels are added from grain sise analysis and fall cone tests.
Efforts were made to mine as much of GSA data from the RKO files in the source data, while using a curve manager to avoid duplicates.

Development and use of these scripts covered a period of ca. 1 month, with GSA interpretation, SGF file parser, and SND parser as input.

## map of Norway
A script was written to visualize where soundings were found in Norway using Matplotlib.
This additionally required a quick'n dirty parser for the SOSI fileformat.

## output
The output from this package are .json files with total sounding segments, combined with labels from grain sise analysis and fall cone tests.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.14840971.svg)](https://doi.org/10.5281/zenodo.14840971)
