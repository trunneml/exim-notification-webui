# Glossary

| Term | Code name | Meaning |
|---|---|---|
| Notify account | `NotifyAccount` | A group of notify clients. Later the unit of permissions: a user manages the notify clients of their notify accounts. |
| Notify client | `NotifyClient` | One SMTP login on exim-notification-relay, usually one device. Belongs to one notify account. |
| Username | `NotifyClient.username`, `NotifyClientAdminForm.generate_username` | The login name of a notify client on the relay, in lower case. Suggested as three random groups of four characters without look-alikes (`k7mp-x3qh-9wze`); an existing name can be kept. |
| Client password | `NotifyClient.password`, `NotifyClientAdminForm.generate_password` | The SMTP AUTH password of a notify client. Only its hash (`NotifyClient.password_hash`) is stored: a bcrypt hash made when the notify client is saved, or the hash from a relay clients file; it can be replaced, never shown again. |
| Destination | `NotifyClient.destination` | The address that receives every mail the notify client sends; the relay rewrites all recipients to it. |
| Trusted recipients | `trusted_recipients` | Recipients of a notify client that the relay does not rewrite to the destination. Upcoming feature: no notify client has any yet. |
| Enabled | `NotifyClient.enabled` | Only an enabled notify client can log in on the relay. |
| Relay view | `relay.relay_clients` | The database view exim-notification-relay reads the enabled notify clients from. |
| Relay role | `enw_relay` | The PostgreSQL role of the relay; it can read only the relay view. |
| Relay clients file | `import_relay_clients` | The file in which exim-notification-relay keeps its clients without a database, one line `username:password-hash:destination[:trusted-recipients]` per client. |
| Relay client | `RelayClient` | One line of a relay clients file; the import makes a notify client from it. |
