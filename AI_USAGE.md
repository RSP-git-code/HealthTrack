# AI Usage Disclosure

- **Tool:** Claude Code (Claude Sonnet) was used to assist with implementing the project based on the written implementation plan.

- **Areas assisted:** Project scaffolding, Django data model, API endpoints, frontend (HTML/CSS/JavaScript), automated tests, sample data setup, the 30-day severity chart, launcher batch files, and documentation.

- **Testing performed:** Ran `python manage.py test` (19 tests) and performed manual checks of the API endpoints, frontend and launcher scripts in the development environment.

- **My review and verification and Changes I made :** Reviewed the generated implementation and tested the main application flows. Noticed that previously stored records seemed to disappear after closing and reopening the application. Investigation showed the database kept the data; the page just did not reload the table after a refresh. Claude Code fixed this by remembering the last viewed patient ID for the current browser tab (sessionStorage), so the table reloads after a page refresh.
(2) Issues with logs unable to delete  tested unrequired log so about to create an admin account in backend inorder to delete the not required logs.I fixed it by creating an admin account and deleting unrequired systemlogs
(3) Issues with displaying the line graph fixed by migrating the changes in the backend my stopping the server
(4) Changed the line graph by adding color for different severity levels (7-10)Red:Severe ,(4-6) Yellow: mild/moderate, (1-3)Green:Mild to make it easier for users.
(5) Tried various edgecases where the  userinput could cause issue and how to display the message to the users such that they can view their details easily.
(6) Implemented a regex on the patient ID input (there is no login) so that a log can only be created for an ID of the form PT-1 (the hyphen is optional) if anyone enters their symptoms and severity and enter pt-1 .The database shows PT-1 while viewing and also is stored as PT-1 in saving

