This is my code from working with Django and web development.
It isn't deployed (I don't want to pay for AWS), but my code and the webpage 
is viewable. This was created for an assignment where we had to build a complex webpage,
but all the code is mine except for makedata.py and makedata-updated.py. 
The html is in grades templates, and python and Django is used to maintain security 
and set up users and interact with a database.

The Superuser user can view all assignments and how many are graded,
the TA's can view all of their assigned sumbissions and grade them,
and Students can submit to assignmets not past due and view their total
grade.

To run it in terminal do first run:
python3 manage.py makemigrations
rm db.sqlite3
python3 manage.py migrate
python3 makedata.py

This makes an sqlite db of users, submissions, and assignments

From here run
python3 manage.py runserver

Open a browser and go to
http://localhost:8000/

The users are (username, password)
Superuser: (david, david)
TAs: (g, g), (h, h)
Students: (a, a), (b, b), (c, c), (d, d)