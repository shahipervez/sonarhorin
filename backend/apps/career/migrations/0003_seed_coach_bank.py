from django.db import migrations


def seed(apps, schema_editor):
    from apps.career.data.coach_bank import BANK
    Q = apps.get_model("career", "CoachQuestion")
    if Q.objects.exists():
        return
    Q.objects.bulk_create([Q(area=a, skills=s, difficulty=d, text=t, options=o, answer_index=i, explanation=e)
                           for a, s, d, t, o, i, e in BANK])


class Migration(migrations.Migration):
    dependencies = [("career", "0002_coachquestion_mockinterview")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
