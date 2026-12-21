# Operator Tooling Landscape

## Framework comparison

| Framework | Language | Best for |
|-----------|----------|---------|
| controller-runtime | Go | Full control, production-grade operators |
| kubebuilder | Go | Scaffolded structure, predictable layout |
| operator-sdk | Go | OpenShift/OLM, Helm/Ansible operators |
| KOPF | Python | Async-first, decorator-based, fast iteration |
| java-operator-sdk | Java | JVM shops |
| metacontroller | Any | Webhook-based, language-agnostic |

## Decision tree

1. **Go?** → controller-runtime (max control) or kubebuilder (scaffolded)
2. **OpenShift/OLM target?** → operator-sdk
3. **Python?** → KOPF
4. **Java?** → java-operator-sdk
5. **Polyglot / simple webhooks?** → metacontroller

## This project

Uses **controller-runtime** (Go) — correct choice for a production-grade multi-tenant operator with complex provisioning logic.

## Migration effort

| From → To | Effort |
|-----------|--------|
| controller-runtime → kubebuilder | Low |
| kubebuilder → operator-sdk | Medium |
| Go → Python/Java | High |
| Helm chart → operator | High |
