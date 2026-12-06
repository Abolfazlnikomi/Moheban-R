from itertools import chain
from tempfile import TemporaryFile

from django.http import FileResponse
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE

from .jalali import jalali_display
from .models import VolunteerField, VolunteerSelection


def excel_response(filename, headers, rows):
    workbook = Workbook(write_only=True)
    sheet = workbook.create_sheet('ثبت‌نام‌ها')
    sheet.sheet_view.rightToLeft = True
    for row in chain((headers,), rows):
        cells = []
        for value in row:
            if isinstance(value, str):
                cell = WriteOnlyCell(sheet, value=ILLEGAL_CHARACTERS_RE.sub('', value))
                cell.data_type = 's'
                cells.append(cell)
            else:
                cells.append(value)
        sheet.append(cells)
    stream = TemporaryFile()
    try:
        workbook.save(stream)
        stream.seek(0)
    except Exception:
        stream.close()
        raise
    response = FileResponse(stream, as_attachment=True, filename=filename,
                            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Cache-Control'] = 'private, no-store'
    return response


def volunteer_export_options(queryset):
    historical = {}
    for field_id, value in VolunteerSelection.objects.filter(application__in=queryset).order_by(
        'field_id', 'value'
    ).values_list('field_id', 'value').distinct():
        historical.setdefault(field_id, []).append(value)
    groups = []
    for field in VolunteerField.objects.all():
        values = field.option_values() if field.active and field.kind in VolunteerField.CHOICE_KINDS else []
        values = dict.fromkeys([*values, *historical.get(field.pk, [])])
        if values:
            groups.append((field.label, [(f'{field.pk}:{value}', value) for value in values]))
    return groups


def filter_volunteer_option(queryset, token):
    field_id, separator, value = token.partition(':')
    if not (separator and field_id.isascii() and field_id.isdigit() and len(field_id) <= 18
            and 0 < len(value) <= 120):
        return queryset.none()
    return queryset.filter(selections__field_id=int(field_id), selections__value=value)


def display_volunteer_answer(value):
    return '، '.join(value) if isinstance(value, list) else value


def volunteer_export(queryset):
    columns = dict(VolunteerField.objects.filter(key__isnull=True, active=True).values_list('pk', 'label'))
    for answers in queryset.values_list('answers', flat=True).iterator():
        for answer in answers:
            columns.setdefault(answer['id'], answer['label'])

    def rows():
        for app in queryset.iterator():
            answers = {answer['id']: display_volunteer_answer(answer['value']) for answer in app.answers}
            yield (app.first_name, app.last_name, app.phone, app.national_id, jalali_display(app.birth_date),
                   app.get_status_display(), timezone.localtime(app.created_at).isoformat(),
                   *(answers.get(field_id, '') for field_id in columns))

    return excel_response(
        'volunteer-applications.xlsx',
        ('نام', 'نام خانوادگی', 'شماره تماس', 'کد ملی', 'تاریخ تولد (شمسی)', 'وضعیت', 'زمان ثبت', *columns.values()),
        rows(),
    )


def campaign_export(campaign):
    entries = list(campaign.entries.all())
    columns = dict.fromkeys((field.pk, field.label) for field in campaign.fields.all())
    for entry in entries:
        columns.update(dict.fromkeys((answer['id'], answer['label']) for answer in entry.answers))

    def rows():
        for entry in entries:
            answers = {(answer['id'], answer['label']): answer['value'] for answer in entry.answers}
            yield (entry.full_name, entry.phone, timezone.localtime(entry.created_at).isoformat(),
                   *(answers.get(key, '') for key in columns))

    return excel_response(
        f'campaign-{campaign.pk}.xlsx',
        ('نام و نام خانوادگی', 'شماره تماس', 'زمان ثبت', *(label for _, label in columns)),
        rows(),
    )
