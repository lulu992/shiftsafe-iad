# Third-Party Notices

## SSPCAB

`src/shiftsafe_iad/models/efficientad_sspcab.py` imports the SSPCAB layer from
Anomalib 2.4.2 rather than copying the separate reference repository:

- Project: Anomalib
- Source: https://github.com/open-edge-platform/anomalib
- License: Apache License 2.0
- Original method: Self-Supervised Predictive Convolutional Attentive Block
  for Anomaly Detection, CVPR 2022
- Paper: https://arxiv.org/abs/2111.09099

The project-specific file only supplies the EfficientAD insertion adapter and
the auxiliary loss integration.

## WTConv

`src/shiftsafe_iad/models/efficientad_wtconv.py` contains an adapted subset of
the WTConv implementation from:

- Project: Wavelet Convolutions for Large Receptive Fields
- Authors: Shahaf Finder, Roy Amoyal, Eran Treister, Oren Freifeld
- Source: https://github.com/BGU-CS-VIL/WTConv
- Paper: ECCV 2024, https://arxiv.org/abs/2407.05848
- License: MIT

Copyright (c) 2024 Shahaf Finder, Roy Amoyal, Eran Treister, Oren Freifeld

Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in
the Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software is furnished to do so,
subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
