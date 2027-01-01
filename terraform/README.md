# Terraform

The tracked Terraform code currently defines an AWS VPC module with public and
private subnets and an internet gateway. It is not a complete environment
provisioner: no tracked database, cache, storage, or application modules are
present.

The files are infrastructure code, not proof that resources exist or that the
configuration has been validated. No `plan` or `apply` was run for this
documentation update. Review provider credentials, state handling, network
exposure, costs, and approvals before any Terraform operation.
