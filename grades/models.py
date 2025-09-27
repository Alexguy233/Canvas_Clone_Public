from django.db import models
from django.contrib.auth.models import User, Group
from django.core.exceptions import PermissionDenied

# Create your models here.
class Assignment(models.Model):
    title = models.CharField(null=True, blank=True, max_length=200)
    description = models.TextField(null=True, blank=True)
    deadline = models.DateTimeField(null=True, blank=True)
    weight = models.IntegerField(default=0)
    points = models.IntegerField(default=0)

class Submission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, null=True, blank=True) #Check these should all be cascade
    author = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    grader = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='graded_set', null=True, blank=True)
    file = models.FileField(null=True, blank=True)
    score = models.DecimalField(null=True, blank=True, max_digits=5, decimal_places=2)
    def change_grade(self, user, grade):
        if(self.grader != user and not user.is_superuser):
            raise PermissionDenied
        else:
            self.score = grade
    def view_submission(self, user):
        if(user.is_superuser or self.author == user or self.grader == user):
            return self.file
        else:
            raise PermissionDenied
    