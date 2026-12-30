# User Manual — RGPV Student Result Analysis System

## 1. Signing In
- Open the application URL and sign in using your Admin or Student credentials.
- In demo mode, click the **Admin Demo** (`admin / Admin@123`) or **Student Demo** (`student / Student@123`) quick-fill buttons.
- Students without an existing account can register on the **Student Register** tab using their RGPV enrollment number.

## 2. Administrator Workflow
1. **Dashboard:** Use the top Academic Year / Semester selectors and Branch dropdown to slice live KPIs and charts. Train the optional ML model inside the **AI Performance Intelligence** panel.
2. **Students:** Search, sort, add, or delete student profiles; click the eye icon to jump straight to that student's complete result analysis.
3. **Upload Results:**
   - Upload any `.csv`, `.xlsx`, or `.xls` file (try both sample files in `database/sample_data/`!).
   - Adjust the **Column Mapping** dropdowns if headers differ from defaults, then click **Re-Validate Preview**.
   - Review valid rows, duplicate warnings, and invalid-mark errors.
   - Click **Confirm & Import** — SGPA, CGPA, and backlogs recalculate automatically. Download the error report CSV for any skipped rows.
4. **Subject, Semester & Backlog Analysis:** Identify high-failure subjects, track improving vs declining students, and monitor multiple-backlog warning badges.
5. **Topper Analysis:** Always pick the grading scheme first so rankings stay fair across batches.
6. **Reports:** Export any of the 6 report types in **PDF** (with embedded charts) or **Excel (`.xlsx`)** format.
7. **Settings:** Add branches, academic years, update passwords, and review configurable grading schemes.

## 3. Student Workflow
- Log in to view your personal SGPA/CGPA progression, latest marks percentage, backlog history, and personalized study recommendations.
- Download your own **Individual Student Result Report** as PDF or Excel. Access to any other student's records is blocked server-side.
