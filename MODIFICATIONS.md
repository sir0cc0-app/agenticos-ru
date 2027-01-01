# Modifications to AgenticOS

This repository is an unofficial modified distribution of
[AgenticOS](https://github.com/vstorm-co/agenticos), maintained by
`sir0cc0-app`. It is not affiliated with or endorsed by Vstorm.

The repository started from AgenticOS `v1.109.0`, upstream commit
`1e25d4fa94ba4249c0eaedff93bfed28fbd00d4a`, and has been updated to
AgenticOS `v1.118.1`, upstream commit
`115710bf3daa6cf043a0a5d4a767f23f25523193`, and then to AgenticOS `v1.138.0`,
upstream commit `6315bad6e2acd596b35476b18b6aecad345163b9`.

## Modified areas

This distribution includes:

- GitHub Actions, release, image-publication and deployment hardening for this
  repository;
- CI and documentation adjustments required to operate the modified repository;
- Russian message catalogs, locale routing, account preferences and prompt-language
  behavior;
- Russian desktop, native-start and widget strings;
- documentation and operator guidance for the Russian distribution.

The complete change record is the Git history. Important provenance points are
listed below so they remain visible outside an individual file format.

## Russian localization provenance

Russian localization work by Sukharev Andrey was adapted from the public
`SukharevAndrey/agenticos` branch `feat/ru-console`:

| Area | Adapted commit | Original source commit(s) |
|---|---|---|
| Message catalog | `b0cb47ee1c54c7f79c34406390468d9d0478678f` | `aebcdbe517ee38b130e70ba9b04849f8660930b5` |
| Backend behavior | `92474f0ebf8da500dfc5b29f7484da95634f0d5a` | `1980c64d1eba24e65f8f1cc0d0c6d915bf347e03`, `850125eaab76bd400725b7b308c2a18d05eec537` |
| Desktop support | `feaa346bb8d246a669b60d7fd4eadf8189608932` | `1980c64d1eba24e65f8f1cc0d0c6d915bf347e03` |

Those adapted commits retain Sukharev Andrey as their author. Pull Request 3 was
merged into the public default branch as commit
`9067433f447a5f9957fd3f61c6e32ab89c94c78c`. The catalog was subsequently
synchronized with the AgenticOS `v1.118.1` English schema and completed for every
message at that version except the separate Polish legal-text subtree.

## Upstream update

The `v1.138.0` integration preserves the repository's release hardening,
unofficial-distribution notices and Russian locale behavior while incorporating
the upstream application, documentation, mobile and database-migration changes.
Production deployment and database migration remain separate operator-controlled
steps and are not implied by this source update.

## Public-readiness hardening

The private default branch received the reviewed public-readiness hardening in
squash commit `37659dcdf7556bf205a090880005a8d11d3db60c`. That change modifies
workflow trust boundaries, permissions, dependency pinning, release and image
publication, deployment recovery, documentation and attribution notices.

## Licence and marks

AgenticOS and these modifications are distributed under the Apache License 2.0.
The original `LICENSE`, `NOTICE`, copyright notices and third-party notices are
retained. See `THIRD_PARTY_NOTICES.md`, `frontend/NOTICE` and `docs/licenses.md`
for the component inventory and its recorded open findings.

The Apache License does not grant rights to the AgenticOS or Vstorm trademarks.
Their names are used only to identify the origin of the upstream work. This
repository does not claim to be an official AgenticOS release.
