# Tenant-Specific Services

The future extension point of the System Architecture diagram: a service made for one tenant subscribes
to the events it needs (for example ComplaintCreated) and works beside the shared system.

There is no code here yet. Today the `complaint_created` queue has one consumer, the AI Microservice, so
a service added here needs its own queue bound to the events it wants (a fanout exchange), declared next
to the others in `message_broker/messaging_topology_declaration.py`.
