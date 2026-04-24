# PyCSD - Python Code Smell Detector

Detects **Long Method**, **Long Parameter List**, and **Large Class** code smells in Python files in real-time using a trained Random Forest classifier.

## How it works
- Both the app and the Visual Studio Code extension of PyCSD have the same files: metrics.py and smell_detector_model_lrfs.py.
- metrics.py extracts the needed metrics via AST for the model.
- smell_detector_model_lrfs.py integrates the joblib models with the metrics to detect if there is any code smell.
- The app has app.py, a PySide6 app that allows users to be able to analyze a single file or an entire folder to detect the code smells in the Python files. 
- The extension has run_detector.py that allows it to run an .exe application that detects every single code smell once you open a Python file in focus.

## Limitations
- The CSVs and joblib models must not be missing from the directory.
- The extension only works properly with Windows - you need to install the required packages yourself for Mac and Linux users before being able to use the .py file itself.

## Footnote
This extension is made possible as an advancement on research done by Vatanapakorn et al. (Vatanapakorn, N., Soomlek, C., & Seresangtakul, P. (2022). Python Code Smell Detection Using Machine Learning. 2022 26th International Computer Science and Engineering Conference (ICSEC), 128–133. https://doi.org/10.1109/ICSEC56337.2022.10049330).