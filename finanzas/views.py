from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from alumnos.models import Matricula
from .models import CuentaPorCobrar, Pago
from .forms import PagoForm


@login_required
def estado_cuenta_matricula(request, matricula_id):
    matricula = get_object_or_404(
        Matricula.objects.select_related('alumno', 'seccion', 'responsable'),
        id=matricula_id
    )
    cuentas = CuentaPorCobrar.objects.filter(matricula=matricula).order_by('fecha_vencimiento', 'id')
    
    return render(request, 'finanzas/estado_cuenta.html', {
        'matricula': matricula,
        'cuentas': cuentas,
        'hoy': timezone.now().date(),
    })


@login_required
@transaction.atomic
def registrar_pago(request, cuenta_id):
    cuenta = get_object_or_404(
        CuentaPorCobrar.objects.select_related('matricula__alumno', 'matricula__responsable'),
        id=cuenta_id
    )
    
    # Calcular cuánto ya se ha abonado a esta cuota (por si hubo pagos parciales)
    total_pagado_previo = cuenta.pago_set.aggregate(total=Sum('monto_pagado'))['total'] or 0
    saldo_pendiente = cuenta.monto_pactado - total_pagado_previo

    if request.method == 'POST':
        form = PagoForm(request.POST)
        if form.is_valid():
            pago = form.save(commit=False)
            if pago.monto_pagado <= 0 or pago.monto_pagado > saldo_pendiente:
                messages.error(request, f"El monto debe ser mayor a 0 y no exceder el saldo pendiente (S/ {saldo_pendiente}).")
            else:
                pago.obligacion = cuenta
                pago.fecha_pago = timezone.now()
                pago.save()

                # Actualizar estado de la CuentaPorCobrar
                nuevo_total = total_pagado_previo + pago.monto_pagado
                if nuevo_total >= cuenta.monto_pactado:
                    cuenta.estado = 'PAGADO'
                else:
                    cuenta.estado = 'PARCIAL'
                cuenta.save(update_fields=['estado'])

                messages.success(request, f"Pago de S/ {pago.monto_pagado} registrado correctamente.")
                return redirect('finanzas:estado_cuenta', matricula_id=cuenta.matricula.id)
    else:
        form = PagoForm(initial={
            'apoderado': cuenta.matricula.responsable,
            'monto_pagado': saldo_pendiente,
        })

    return render(request, 'finanzas/pago_form.html', {
        'form': form,
        'cuenta': cuenta,
        'saldo_pendiente': saldo_pendiente,
    })
# Create your views here.
