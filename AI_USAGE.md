# AI Usage Disclosure

- **Tool:** Claude Code (Claude Sonnet) was used to assist with implementing the project based on the written implementation plan.

- **Areas assisted:**  Django data model, API endpoints, frontend (HTML/CSS/JavaScript), automated tests, sample data setup, the 30-day severity chart, launcher batch files.

- **Testing performed:** Ran `python manage.py test` (19 tests) and performed manual checks of the API endpoints, frontend and launcher scripts in the development environment.

- **My review and verification and Changes I made :**

  1. Reviewed the generated implementation and tested the main application flows. Noticed that previously stored records seemed to disappear after closing and reopening the application. Investigation showed the database kept the data; the page just did not reload the table after a refresh.
  2. I could not delete unwanted test logs from the page, so I created a Django admin account and deleted them there.
  3. The line graph was not visible because an old page was still open. Restarting the server, reloading the page and adding a separate Graph view fixed it.
  4. Changed the line graph by adding color for different severity levels
     - **Red:** Severe (7–10)
     - **Yellow:** Moderate (4–6)
     - **Green:** Mild (1–3)

     This makes the graph easier for users to read.
  5. Tried various edgecases where the  userinput could cause issue and how to display the message to the users such that they can view their details easily.
  6. Implemented a regex on the patient ID input (there is no login) so that a log can only be created for an ID of the form PT-1 (the hyphen is optional) if anyone enters their symptoms and severity and enter pt-1 .The database shows PT-1 while viewing and also is stored as PT-1 in saving
