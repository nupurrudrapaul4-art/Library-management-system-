LIBRARY MANAGEMENT SYSTEM - SQLITE OFFLINE EDITION

This is a separate offline edition of the Library Management System.
It uses SQLite and does not need MySQL, TiDB Cloud, Wi-Fi or internet.

FEATURES
- Dashboard with books, copies, members, issued and overdue counts
- Add, edit, delete and search books
- Add, edit, delete and search members
- Issue and return books
- 14-day loan period
- Fine calculation at Rs. 5 per overdue day
- Local database file named library.db

BUILD THE WINDOWS PORTABLE APP USING GITHUB (NO WINDOWS PC REQUIRED TO BUILD)
1. Create a new GitHub repository.
2. Upload all files and folders from this project ZIP into the repository's main branch.
   IMPORTANT: Upload the contents of this folder, including the hidden .github folder.
3. Open the repository's Actions tab.
4. Select 'Build Windows portable app' from the workflow list.
5. Press 'Run workflow'. Wait until the run finishes successfully.
6. Open the completed run and download the 'LibrarySystem-Windows-Portable' artifact.
7. Extract that ZIP on Windows. Open the LibrarySystem folder and run LibrarySystem.exe.

RUN FROM SOURCE ON WINDOWS
1. Install Python 3 with Tcl/Tk support.
2. Open Command Prompt in this folder.
3. Run: py main.py

DATABASE AND PEN DRIVE USE
- The app creates library.db automatically beside the program the first time it runs.
- Keep library.db with the program folder. It contains all books, members and loan history.
- Copy the COMPLETE LibrarySystem folder to the USB drive, not just the EXE.
- Run LibrarySystem.exe from the USB drive on a compatible Windows 10/11 64-bit PC.
- Use one computer at a time. Close the app before removing the USB drive.
- Back up library.db regularly. Never unplug the drive while the app is open.

NOTES
- The EXE is built by GitHub's Windows runner; this source ZIP itself is not an EXE.
- The original MySQL project remains unchanged and should be kept separately if required for school evaluation.
- This SQLite edition stores data locally and does not automatically sync between computers.
