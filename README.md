# StrokeTriad figure 1 C–E reproducibility

This package reproduces the descriptive, slice-level analyses in panels C–E. It uses the NCCT Images archive (Zenodo DOI 10.5281/zenodo.21162781, CC BY 4.0 as stated by the source) and the corrected CAULE-ANOM.xlsx workbook supplied directly by the dataset authors. The image archive is available from the source dataset. The corrected workbook was supplied directly by the dataset authors and is not included. Request the corrected workbook from the data providers and confirm permission for your use. The source dataset licence is not assumed to cover redistribution of the separate correction. Do not publish personal correspondence or individual images without appropriate permission.

## Run

Install Python 3.10 or later and run `python -m pip install -r requirements.txt`. Provide the exact release archive and the corrected workbook. Both SHA-256 checks are enforced before analysis. The workbook originally included in the archive is not the corrected version. `test_output/` contains the verified aggregate output for comparison.

```
python reproduce.py --archive "path/to/NCCT Images.zip" --workbook "path/to/CAULE-ANOM.xlsx" --output output
```

Input archive SHA-256 `e2e45ae95d8e0e0e95fc30728f4e1312404872a093404af47f4dca609c323b14`.
Corrected workbook SHA-256 `3722573a45cd860c739619efc45b1aed26f2a455b17ce3da428a8d8691417fba`.

## Method

Match each JPEG key to the corrected sheet and map the seven slice-level classes to anterior ischemia, posterior ischemia and hemorrhage, including combined classes. Hash raw JPEG bytes, link prefixes sharing identical image content and compute the connected components across all images, including images subsequently excluded for inconsistent labels. Count each distinct image hash once. Exclude an entire hash group if its copies have different labels. For panel C, group the retained image hashes into mutually exclusive ischemia only, hemorrhage only, both findings and no finding. Order groups by positive fraction with deterministic tie breakers. For panel D, rank groups independently by the number of positive slices per label and calculate cumulative shares. For panel E, independently evaluate all groups, exclusion of the largest group, exclusion of the two largest groups and restriction to single-prefix groups. Group size is the count of retained unique slices.

The expected result is 7,965 source images, 329 extra identical copies, 26 conflicting image-content groups excluded, 7,610 retained slices and 69 linked-identifier groups, 51 of which contain both positive and negative slices. The two-largest-group exclusion gives 49/67 and the independent single-prefix restriction gives 44/61. The scripts enforce the numbers and exit on mismatched inputs. Outputs are aggregate tables and contain no source image names or identifiers.

These connected groups are analysis units, not verified independent patients or individual CT examinations. A negative slice has no recorded stroke finding on that slice. The code does not establish an independent clinical diagnosis or evaluate patient-level performance. The corrected table and combined-class dictionary are based on direct author correspondence and should be independently archived or cited with permission for long-term reproduction.

## Scope and source attribution

Source dataset: https://doi.org/10.5281/zenodo.21162781. The data providers explained the 000036/000037 annotation-key interchange affecting 62 records and supplied the corrected table directly. The code reads that table as supplied and does not apply a second swap. The workbook preserves its original metadata. Figure panels F–G are published external summaries and are not reproduced by this package. The study-level reference standard and clinical workflow outcomes are not established by these slice annotations.

This repository distributes code and aggregate tables only. The corrected workbook and source images are excluded.
