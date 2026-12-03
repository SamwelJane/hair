# Administrator MFA recovery

This runbook covers an administrator who has lost both their authenticator and
all recovery codes. Use it only for a real lockout or a scheduled recovery
drill.

## Prevent lockout

- Maintain at least two separate, named, active `ADMIN` accounts with MFA
  enrolled. Do not share accounts.
- Keep each admin's one-time recovery codes in the approved password manager
  or offline vault, separate from the authenticator device.
- The admin user screen warns when fewer than two active MFA admins exist. The
  API blocks deactivation of an MFA-enabled admin if it would leave fewer than
  two; add and enroll a replacement before offboarding an admin.
- For an ordinary lost-device case, another MFA-enabled admin uses **Admin →
  Users → Reset MFA**. The action requires a reason, revokes the target's
  access and refresh sessions, sends an email notice when email delivery is
  configured (otherwise the acting admin must use a verified contact channel),
  and requires MFA enrollment again.

## Last-admin lockout

1. Open an incident or change ticket. Record the target admin, reason, and
   approver. Do not put passwords, MFA codes, or recovery codes in the ticket.
2. Two different authorized people verify the request using the organization's
   approved identity and employment checks. At least one must be the designated
   system owner. Record their names or staff IDs in the ticket.
3. The operator signs in to the protected deployment/control-plane shell using
   their individual infrastructure account. Do not expose a recovery HTTP
   endpoint or use a shared server login.
4. Run the recovery command from the backend application environment, supplying
   the target admin UUID and ticket reference:

   ```sh
   python -m app.scripts.recover_admin_mfa \
     --user-id <ADMIN_UUID> \
     --ticket <APPROVED_TICKET> \
     --operator <OPERATOR_ID> \
     --approved-by <DIFFERENT_APPROVER_ID> \
     --confirm
   ```

5. The command accepts only an existing, active `ADMIN` account with an MFA
   enrollment. It clears that enrollment, increments the account session
   version, revokes refresh tokens, and writes an audit event containing the
   ticket and both operator identities. The command does not change the
   account password or create a new administrator.
6. Notify the affected admin through their verified contact channel. Email is
   sent when Resend is configured; otherwise the operator must send the notice
   manually. Ask them to sign in with their password and enroll a new
   authenticator. If their password is also lost, use the separate password
   recovery process after identity verification.
7. Review the audit event, confirm the admin can enroll and sign in, and close
   the ticket. Rotate any recovery codes that may have been exposed.

Never update MFA columns directly in SQL. If the command fails, stop and
escalate through the hosting provider's access-recovery process. A recovery
drill should be performed in a non-production environment before launch and
periodically afterward.
