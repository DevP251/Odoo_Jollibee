# Execute Code action on a sale.order Automation Rule with trigger On webhook.
# Target Record: model.search([('client_order_ref', '=', 'WC-' + str(payload.get('order_id')))], limit=1)

request_id = (payload.get('request_id') or '').strip()
order_id = payload.get('order_id')
email = (payload.get('billing_email') or '').strip().lower()
sku = (payload.get('sku') or '').strip()
issue_type = (payload.get('issue_type') or '').strip()
description = (payload.get('description') or '').strip()

if not request_id or not order_id or not email or not sku or not description:
    raise UserError('Complaint payload is incomplete.')
if issue_type not in ('missing', 'wrong', 'quality', 'delivery', 'other'):
    raise UserError('Unknown complaint type.')

existing = env['jollibee.order.complaint'].search(
    [('external_request_id', '=', request_id)], limit=1
)
if not existing:
    reference = 'WC-' + str(order_id)
    order = record
    if order.client_order_ref != reference or (order.partner_id.email or '').strip().lower() != email:
        raise UserError('Matching Odoo order and customer not found.')

    order_line = env['sale.order.line'].search([
        ('order_id', '=', order.id),
        ('product_id.default_code', '=', sku),
    ], limit=1)
    if not order_line:
        raise UserError('The complained item is not on this order.')

    complaint = env['jollibee.order.complaint'].create({
        'name': 'Complaint for ' + reference,
        'order_id': order.id,
        'order_line_id': order_line.id,
        'issue_type': issue_type,
        'description': description,
        'origin': 'website',
        'external_request_id': request_id,
        'user_id': order.user_id.id or env.user.id,
    })
    if issue_type in ('missing', 'wrong'):
        complaint.activity_schedule(
            'mail.mail_activity_data_call',
            date_deadline=datetime.date.today() + datetime.timedelta(days=1),
            summary='Call customer about ' + reference,
            user_id=complaint.user_id.id,
        )
    log('Created complaint %s for %s' % (complaint.id, reference))
