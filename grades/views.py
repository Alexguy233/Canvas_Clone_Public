from django.shortcuts import render, get_object_or_404, redirect, HttpResponse
from django.contrib.auth import authenticate, login, logout
from . import models
from decimal import Decimal, InvalidOperation
from django.utils import timezone
from django.db.models import Count
from django.utils.http import url_has_allowed_host_and_scheme
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404

# Create your views here.
@login_required
def index(request):
    assignments = models.Assignment.objects.all()
    return render(request, "index.html", {'assignments':assignments})

@login_required
def assignment(request, assignment_id):
    currAssignment = get_object_or_404(models.Assignment, id=assignment_id)
    currentUser = request.user
    
    #used for a student viewing the page
    submissionStatus = ""
    studentScore = 0
    isPastDue = False

    #If superuser, show total submissions for everyone assigned to all graders and the TA block
    if currentUser.is_superuser: 
        totalSubmissions = currAssignment.submission_set.count()
        yourSubmissions = currentUser.graded_set.filter(assignment=currAssignment).count() #all total completed
        totalStudents = models.Group.objects.get(name="Students").user_set.count()
        studentSubmission = None
    #If TA, show the total submissions assigned to you action card.
    elif(is_ta(currentUser)):
        totalSubmissions = currAssignment.submission_set.count()
        yourSubmissions = currentUser.graded_set.filter(assignment=currAssignment).count()
        totalStudents = models.Group.objects.get(name="Students").user_set.count()
        studentSubmission = None
    #if student show the able to submit card 
    elif(is_student(currentUser)):
        totalSubmissions = 0
        yourSubmissions = 0
        totalStudents = 0
        studentSubmission = currAssignment.submission_set.filter(author=currentUser).first()
        isPastDue =  timezone.now() > currAssignment.deadline
        if studentSubmission is not None and studentSubmission.score:
            submissionStatus = "graded"
            studentScore = studentSubmission.score/currAssignment.points*100
        elif studentSubmission is not None and not isPastDue:
            submissionStatus = "notDue"
        elif not isPastDue:
            submissionStatus = "notSubmitted"
        elif studentSubmission is not None and isPastDue:
            submissionStatus = "beingGraded"
        else:
            submissionStatus = "pastDue"
    #Treat as anonymous
    else:
        totalSubmissions = 0
        yourSubmissions = 0
        totalStudents = 0
        studentSubmission = currAssignment.submission_set.filter(author=None).first()
    
    errorMessage = "NoError" 
    error = False
    if request.method == "POST" and is_student(currentUser):
        file = request.FILES.get('inputFile')
        if(file is not None):
            if(file.size < 64000000):
                if(isPDF(file)):
                    if studentSubmission:
                        studentSubmission.file = file
                    else:
                        studentSubmission = models.Submission()
                        studentSubmission.assignment = currAssignment
                        studentSubmission.author = currentUser
                        studentSubmission.grader = pick_grader(currAssignment)
                        studentSubmission.file = file
                        studentSubmission.score = None
                    studentSubmission.save()
                    return redirect(f"/{assignment_id}/")
                else:
                    errorMessage = "File must be a pdf"
                    error = True
            else:
                errorMessage = "File must be below 64 MiB"
                error = True
        else:
            error = False

    context = {
        'currAssignment':currAssignment,
        'totalSubmissions':totalSubmissions,
        'yourSubmissions':yourSubmissions,
        'totalStudents':totalStudents,
        'studentSubmission' : studentSubmission,
        'is_ta' : is_ta(currentUser),
        'is_student' : is_student(currentUser),
        'is_anonymous' : not currentUser.is_authenticated,
        'is_superuser' : currentUser.is_superuser,
        'submissionStatus' : submissionStatus,
        'studentScore' : studentScore,
        'isPastDue' : isPastDue,
        'errorMessage' : errorMessage,
        'error' : error
    }

    return render(request, "assignment.html", context)

def isPDF(inputFile):
    if (next(inputFile.chunks()).startswith(b'%PDF-') and inputFile.name.lower().endswith('.pdf')):
        return True
    else:
        return False

@login_required
def submissions(request, assignment_id):
    currAssignment = get_object_or_404(models.Assignment, id=assignment_id)
    grader = request.user
    if(grader.is_superuser): 
        submissions = currAssignment.submission_set.order_by('author__username')
    elif(is_ta(grader)):
        submissions = currAssignment.submission_set.filter(grader=grader).order_by('author__username')
    else:
        raise PermissionDenied

    errors = {}
    genericErrors = []
    submissions = currAssignment.submission_set.filter(grader=grader).order_by('author__username')

    if request.method == "POST":
        for key in request.POST:
            try:    
                if key.startswith("grade-"):
                    id = int(key.removeprefix("grade-"))
                    try:
                        submission = currAssignment.submission_set.get(id=id)
                    except models.Submission.DoesNotExist:
                        genericErrors.append(f"The ID {id} doesn't exist in this Assignment")
                    errors[id] = updatesubmission(request, currAssignment, key, grader, submission)
            except Exception:
                genericErrors.append("Something went wrong")

        if errors or genericErrors:
            context = {
                'submissions':submissions,
                'currAssignment' : currAssignment,
                'errorDictionary' : errors,
                'genericErrors' : genericErrors
            }
            return render(request, "submissions.html", context)
        return redirect(f"/{assignment_id}/submissions/")

    context = {
        'submissions':submissions,
        'currAssignment' : currAssignment,
        'errorDictionary' : errors,
        'genericErrors' : genericErrors
    }

    return render(request, "submissions.html", context)

@login_required
def updatesubmission(request, currAssignment, key, user, submission):
    #Each key is a submission
        gradeEntered = request.POST[key].strip()
        errorList = []
        #Check to make sure grade ID exists in assignment
        
        if len(gradeEntered) == 0:
            submission.change_grade(user, None)
        else:
            try:    
                grade = Decimal(gradeEntered)
            except InvalidOperation:
                errorList.append(f"grade entered {gradeEntered} is not a number")
                return errorList
            if grade < 0:
                errorList.append("grade must be positive")
            if grade > currAssignment.points:
                errorList.append(f"assignment maximum is {currAssignment.points}")
            if not errorList:
                # submission.score = grade
                submission.change_grade(user, grade)
                submission.save()
                return errorList
            
        return errorList

@login_required
def profile(request):
    #needs one row per assignment, for each graded coundt
    #how many are assigned to g and how many are graded
    assignments = models.Assignment.objects.all()
    totalScore = 0
    if is_ta(request.user):
        grader = request.user
        name = grader.get_full_name()
        userType = "ta"
    elif is_student(request.user):
        grader = None
        name = request.user.get_full_name()
        userType = "student"
    elif request.user.is_superuser:
        grader = None
        name = request.user.get_full_name()
        userType = "super" 
    else:
        grader = None
        name = "AnonymousUser"
        userType = "anonymous"
    
    if userType == "ta":
        for assign in assignments:
            yourSubmissions = assign.submission_set.filter(grader = grader)
            assign.submissionsAssigned = yourSubmissions.count()
            assign.submissionsGraded = yourSubmissions.exclude(score=None).count()
    
    elif userType == "student":
        totalScore = 0
        totalEarnedPoints = 0
        totalPossiblePoints = 0
        for assign in assignments:
            studentSubmission = assign.submission_set.filter(author=request.user).first()
            assign.isSubmitted = studentSubmission is not None
            if assign.isSubmitted:
                assign.isGraded = studentSubmission.score is not None
            else:
                assign.isGraded = False
            assign.isPastDue = assign.deadline < timezone.now()
            if assign.isPastDue:
                if assign.isGraded:
                    assign.studentScore = studentSubmission.score/assign.points*100
                    totalEarnedPoints += studentSubmission.score
                    totalPossiblePoints += assign.points
                elif not assign.isSubmitted: 
                    totalPossiblePoints += assign.points
        if totalPossiblePoints == 0:
            totalScore = 100
        else:
            totalScore = totalEarnedPoints/totalPossiblePoints*100

    context = {
        'assignments':assignments,
        'grader': grader,
        'name' : name,
        'userType' : userType,
        'totalScore':totalScore
    }

    return render(request, "profile.html", context)

def login_form(request):
    if request.method == "POST":
        username = request.POST.get("Username", "")
        password = request.POST.get("Password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            next_url = request.POST["next"]
            if url_has_allowed_host_and_scheme(next_url, None):
                return redirect(next_url)
            else:
                return redirect("/") 
    next_url = request.GET.get("next", "/profile/")
    context = {
        "nextURL" : next_url
    }
    return render(request, "login.html", context)

def logout_form(request):
    logout(request)
    return redirect("/profile/login/")

@login_required
def show_upload(request, filename):
    submission = get_object_or_404(models.Submission, file__endswith=filename)
    file = submission.view_submission(request.user)
    if(isPDF(file)):
        response = HttpResponse(file.open())
        response["Content-Type"] = "application/pdf"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response
    else:
        raise Http404

def is_student(user):
    return user.groups.filter(name="Students").exists()

def is_ta(user):
    return user.groups.filter(name="Teaching Assistants").exists()

def pick_grader(assignment):
    return models.Group.objects.get(name="Teaching Assistants")\
        .user_set.annotate(total_assigned=Count('graded_set'))\
            .order_by('total_assigned').first()