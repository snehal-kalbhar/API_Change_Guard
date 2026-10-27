\# API Change Guard — Windows Release Guide



\## Prerequisites



\- Flutter SDK

\- Visual Studio with Desktop development with C++

\- Required MSVC build tools, CMake tools, and Windows SDK

\- Python 3.12 for backend tests



\## Build the Windows release



From the repository root, run:



```powershell

cd frontend

flutter pub get

flutter analyze

flutter test

flutter build windows --release

```



\## Run backend tests



From the repository root:



```powershell

$env:PYTHONPATH = "$PWD\\backend"

py -3.12 -m pytest .\\backend\\tests -v

```



\## Release output



The release files are generated in:



`frontend/build/windows/x64/runner/Release/`



Keep `frontend.exe`, the Flutter runtime files, and the `data` directory together.



A successful build confirms compilation, not complete runtime functionality. Test backend connectivity and the main application workflows before distributing the release.

