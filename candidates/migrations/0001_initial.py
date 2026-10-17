import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("accounts", "0006_jobseekerprofile_latitude_jobseekerprofile_longitude"),
    ]

    operations = [
        migrations.CreateModel(
            name="SavedCandidateSearch",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=80)),
                ("skills", models.CharField(blank=True, max_length=255)),
                ("location", models.CharField(blank=True, max_length=255)),
                ("projects", models.CharField(blank=True, max_length=255)),
                ("fingerprint", models.CharField(max_length=64)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "recruiter",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="saved_candidate_searches",
                        to="accounts.recruiterprofile",
                    ),
                ),
            ],
            options={
                "ordering": ["name", "pk"],
            },
        ),
        migrations.CreateModel(
            name="CandidateSearchMatch",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("discovered_at", models.DateTimeField(auto_now_add=True)),
                ("read_at", models.DateTimeField(blank=True, null=True)),
                (
                    "candidate",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="search_matches",
                        to="accounts.jobseekerprofile",
                    ),
                ),
                (
                    "search",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="matches",
                        to="candidates.savedcandidatesearch",
                    ),
                ),
            ],
            options={
                "ordering": ["-discovered_at", "-pk"],
            },
        ),
        migrations.AddConstraint(
            model_name="savedcandidatesearch",
            constraint=models.UniqueConstraint(
                fields=("recruiter", "fingerprint"),
                name="unique_recruiter_candidate_search",
            ),
        ),
        migrations.AddConstraint(
            model_name="candidatesearchmatch",
            constraint=models.UniqueConstraint(
                fields=("search", "candidate"), name="unique_saved_search_candidate"
            ),
        ),
    ]
