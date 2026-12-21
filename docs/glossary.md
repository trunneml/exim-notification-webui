# Glossary

| Term | Code name | Meaning |
|---|---|---|
| Notify account | `NotifyAccount` | A group of notify clients. Later the unit of permissions: a user manages the notify clients of their notify accounts. |
| Notify client | `NotifyClient` | One SMTP login on exim-notification-relay, usually one device. Belongs to one notify account. |
| Username | `NotifyClient.username`, `NotifyClientAdminForm.generate_username` | The login name of a notify client on the relay, in lower case. Suggested as three random groups of four characters without look-alikes (`k7mp-x3qh-9wze`); an existing name can be kept. |
| Client password | `NotifyClient.password`, `NotifyClientAdminForm.generate_password` | The SMTP AUTH password of a notify client. Only its bcrypt hash (`NotifyClient.password_hash`) is stored, when the notify client is saved; it can be replaced, never shown again. |
| Destination | `NotifyClient.destination` | The address that receives every mail the notify client sends; the relay rewrites all recipients to it. |
| Enabled | `NotifyClient.enabled` | Only an enabled notify client can log in on the relay. |
| Relay view | `relay.relay_clients` | The database view exim-notification-relay reads the enabled notify clients from. |
| Relay role | `enw_relay` | The PostgreSQL role of the relay; it can read only the relay view. |
