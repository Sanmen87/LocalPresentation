# License matrix

| Repository | Examined commit | Observed license |
|---|---|---|
| [presenton/presenton](https://github.com/presenton/presenton/tree/53ffcb777719ca173d0be69d07e8d202305a2a11) | `53ffcb777719ca173d0be69d07e8d202305a2a11` | Apache-2.0 |
| [pipipi-pikachu/PPTist](https://github.com/pipipi-pikachu/PPTist/tree/f3b57809f553d80782357639e292a475fe71a9ca) | `f3b57809f553d80782357639e292a475fe71a9ca` | AGPL-3.0 |
| [YuxiangChai/OpenSlides](https://github.com/YuxiangChai/OpenSlides/tree/a71d3c02e17c8f9021191deeb9ed0bc030883684) | `a71d3c02e17c8f9021191deeb9ed0bc030883684` | MIT |
| [eigenpal/pptx-editor](https://github.com/eigenpal/pptx-editor/tree/fe0d1b37d08c81ed8e21903b315b7fb9f6c66fc0) | `fe0d1b37d08c81ed8e21903b315b7fb9f6c66fc0` | Apache-2.0 + path-specific exceptions |
| [prayush-gupta/ppt-maker](https://github.com/prayush-gupta/ppt-maker/tree/dfaf9a398bcaf69ac6af19c5c0ba474809fab539) | `dfaf9a398bcaf69ac6af19c5c0ba474809fab539` | MIT |
| [adhikareeprayush/slide-forge](https://github.com/adhikareeprayush/slide-forge/tree/a64436a31d9ed49f1915a8808eefa8da1f80aecb) | `a64436a31d9ed49f1915a8808eefa8da1f80aecb` | MIT |
| [CasualOffice/slides](https://github.com/CasualOffice/slides/tree/2762698ebbc2e2986ef2103798bdd21187182de2) | `2762698ebbc2e2986ef2103798bdd21187182de2` | Apache-2.0 |
| [GrapesJS/grapesjs](https://github.com/GrapesJS/grapesjs/tree/b2c8cadfd87d22e06a51f62493dc7e68a0707db6) | `b2c8cadfd87d22e06a51f62493dc7e68a0707db6` | BSD-3-Clause |
| [konvajs/konva](https://github.com/konvajs/konva/tree/41a62c89bee4ba421aee80fc6be729c24d092d43) | `41a62c89bee4ba421aee80fc6be729c24d092d43` | MIT |
| [konvajs/react-konva](https://github.com/konvajs/react-konva/tree/be9feb46cacfdff6c4c3bb0277b222448c7c94f7) | `be9feb46cacfdff6c4c3bb0277b222448c7c94f7` | MIT |

Licenses were read from actual files, not inferred from GitHub metadata (NOASSERTION does not mean unlicensed). Eigenpal's root/core notices identify exceptions, so Apache status of a wrapper must not be generalized to all modules. GrapesJS core's BSD license must not be generalized to a commercial Studio SDK.

No examined application code is vendored in this change. If paths are copied later, preserve their notices and license texts, record changes and review dependencies and exceptions. PPTist AGPL source is not incorporated into this MIT application. Fonts have their own embedding rights independently of application code. Added runtime libraries: Radix Tabs 1.2.1 (MIT), FontTools 4.69.1 (MIT), Brotli 1.2.1 (MIT), and Zopfli 0.4.3 (Apache-2.0, brought by the FontTools WOFF extra). Python license declarations were checked in installed distribution metadata; exact dependency trees are pinned in lockfiles. The test font is generated from original simple outlines and contains no Windows font data.
