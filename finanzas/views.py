from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from academico.models import Matricula
from .models import ObligacionPago, DetallePago, ComprobantePago
from .forms import ComprobantePagoForm
from decimal import Decimal


def _obtener_saldo_cuota(cuenta):
    """Calcula el saldo pendiente de una ObligacionPago sumando sus DetallePago."""
    pagado = cuenta.detallepago_set.aggregate(total=Sum('monto_aplicado'))['total'] or Decimal('0.00')
    monto_pactado = Decimal(str(cuenta.monto_pactado or 0))
    return monto_pactado - pagado


@login_required
def estado_cuenta_matricula(request, matricula_id):
    matricula = get_object_or_404(
        Matricula.objects.select_related('alumno', 'nivelgrado', 'responsable_apoderado'),
        id=matricula_id
    )
    cuentas = ObligacionPago.objects.filter(matricula=matricula).order_by('fecha_vencimiento', 'id')

    # Anexar el saldo pendiente actual a cada objeto para mostrarlo en la tabla
    for c in cuentas:
        c.saldo_actual = _obtener_saldo_cuota(c)
    
    return render(request, 'finanzas/estado_cuenta.html', {
        'matricula': matricula,
        'cuentas': cuentas,
        'hoy': timezone.now().date(),
    })


@login_required
@transaction.atomic
def registrar_pago(request, matricula_id):
    matricula = get_object_or_404(
        Matricula.objects.select_related('alumno', 'responsable_apoderado'),
        id=matricula_id
    )

    # Obtener los IDs de las cuotas seleccionadas (vienen por GET desde los checkboxes o por POST)
    cuentas_ids = request.POST.getlist('cuentas_ids') or request.GET.getlist('cuentas_ids')
    if not cuentas_ids:
        messages.warning(request, "Selecciona al menos una cuota pendiente para cobrar.")
        return redirect('finanzas:estado_cuenta', matricula_id=matricula.id)

    cuentas = list(
        ObligacionPago.objects.filter(
            id__in=cuentas_ids,
            matricula=matricula
        ).exclude(estado='PAGADO').order_by('fecha_vencimiento', 'id')
    )

    if not cuentas:
        messages.warning(request, "Las cuotas seleccionadas ya se encuentran canceladas.")
        return redirect('finanzas:estado_cuenta', matricula_id=matricula.id)

    # Calcular saldos individuales y total a cobrar
    saldo_total_seleccionado = Decimal('0.00')
    for c in cuentas:
        c.saldo_actual = _obtener_saldo_cuota(c)
        saldo_total_seleccionado += c.saldo_actual

    if request.method == 'POST':
        form = ComprobantePagoForm(request.POST)
        if form.is_valid():
            comprobante = form.save(commit=False)
            monto_recibido = comprobante.monto_total

            if monto_recibido <= Decimal('0.00') or monto_recibido > saldo_total_seleccionado:
                messages.error(
                    request,
                    f"El monto recibido debe ser mayor a S/ 0.00 y no superar el total seleccionado (S/ {saldo_total_seleccionado:.2f})."
                )
            else:
                comprobante.fecha_pago = timezone.now().date()
                comprobante.save()

                # Repartir el monto_recibido entre las cuotas seleccionadas
                dinero_disponible = monto_recibido
                detalles_a_crear = []

                for c in cuentas:
                    if dinero_disponible <= Decimal('0.00'):
                        break

                    monto_a_aplicar = min(dinero_disponible, c.saldo_actual)
                    detalles_a_crear.append(
                        DetallePago(
                            comprobantepago=comprobante,
                            obligacionpago=c,
                            monto_aplicado=monto_a_aplicar,
                        )
                    )

                    # Actualizar estado de la obligación
                    if monto_a_aplicar >= c.saldo_actual:
                        c.estado = 'PAGADO'
                    else:
                        c.estado = 'PARCIAL'
                    c.save(update_fields=['estado'])

                    dinero_disponible -= monto_a_aplicar

                DetallePago.objects.bulk_create(detalles_a_crear)

                messages.success(
                    request,
                    f"Comprobante registrado por S/ {monto_recibido:.2f} aplicado a {len(detalles_a_crear)} cuota(s)."
                )
                return redirect('finanzas:estado_cuenta', matricula_id=matricula.id)
    else:
        form = ComprobantePagoForm(initial={
            'apoderado': matricula.responsable_apoderado,
            'monto_total': saldo_total_seleccionado,
        })

    return render(request, 'finanzas/comprobantepago_form.html', {
        'form': form,
        'matricula': matricula,
        'cuentas': cuentas,
        'saldo_total': saldo_total_seleccionado,
    })
# Create your views here.
