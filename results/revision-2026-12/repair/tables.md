| spec | cond | DriveBy passed (of 6) | improved | regressed | Spectral err/warn | valid-media-example err | Vacuum score | oasdiff breaking | placeholder hits / texts in dup groups / new-or-changed texts | wall s |
|---|---|---|---|---|---|---|---|---|---|---|
| googleapis-com_plus | C0 | 1->1 | - | - | 2/0 -> 2/0 | 0->0 | 57->57 | 0 | 0/0/10 | 16.4 |
| googleapis-com_plus | C1 | 1->4 | P004,P005,P008 | - | 2/0 -> 2/0 | 0->0 | 57->60 | 77 | 0/0/26 | 82.0 |
| googleapis-com_plus | C2 | 1->5 | P002,P004,P005,P008 | - | 2/0 -> 2/0 | 0->0 | 57->61 | 77 | 0/0/27 | 124.8 |
| amazonaws-com_AWSMigrationHub | C0 | 1->1 | - | - | 0/17 -> 0/17 | 0->0 | 10->10 | 0 | 0/0/17 | 29.4 |
| amazonaws-com_AWSMigrationHub | C1 | 1->2 | P001 | - | 0/17 -> 0/17 | 0->0 | 10->25 | 18 | 0/0/0 | 31.3 |
| amazonaws-com_AWSMigrationHub | C2 | 1->1 | - | - | 0/17 -> 0/17 | 0->0 | 10->10 | 2 | 0/0/20 | 41.1 |
| twilio-com_twilio_insights_v1 | C0 | 0->0 | - | - | 112/26 -> 112/23 | 0->0 | 10->10 | 0 | 0/0/10 | 17.4 |
| twilio-com_twilio_insights_v1 | C1 | 0->2 | P005,P008 | - | 112/26 -> 110/26 | 0->0 | 10->10 | 2 | 0/0/2 | 34.2 |
| twilio-com_twilio_insights_v1 | C2 | 0->2 | P005,P008 | - | 112/26 -> 111/26 | 0->0 | 10->10 | 0 | 0/0/1 | 21.7 |
| nexmo-com_reports | C0 | 0->0 | - | - | 36/7 -> 31/7 | 4->0 | 24->24 | 4 | 0/0/1 | 16.5 |
| nexmo-com_reports | C1 | 0->2 | P005,P008 | - | 36/7 -> 21/7 | 4->0 | 24->27 | 29 | 0/0/11 | 51.6 |
| nexmo-com_reports | C2 | 0->2 | P005,P008 | - | 36/7 -> 33/7 | 4->4 | 24->24 | 11 | 0/0/2 | 26.9 |
| vtex-local_Marketplace-APIs | C0 | 1->1 | - | - | 0/0 -> 0/0 | 0->0 | 67->67 | 0 | 0/0/5 | 12.5 |
| vtex-local_Marketplace-APIs | C1 | 1->3 | P005,P008 | - | 0/0 -> 0/3 | 0->0 | 67->65 | 0 | 0/0/10 | 40.6 |
| vtex-local_Marketplace-APIs | C2 | 1->3 | P005,P008 | - | 0/0 -> 0/0 | 0->0 | 67->72 | 0 | 0/0/24 | 96.6 |
| vonage-com_vgis | C0 | 0->0 | - | - | 12/19 -> 12/12 | 0->0 | 52->52 | 0 | 0/0/11 | 18.2 |
| vonage-com_vgis | C1 | 0->2 | P005,P008 | - | 12/19 -> 8/19 | 0->0 | 52->58 | 24 | 0/0/16 | 45.1 |
| vonage-com_vgis | C2 | 0->2 | P005,P008 | - | 12/19 -> 8/24 | 0->0 | 52->68 | 22 | 1/0/23 | 58.0 |
| petstore-v3 | C0 | 1->1 | - | - | 0/2 -> 0/2 | 0->0 | 79->79 | 15 | 0/0/7 | 16.4 |
| petstore-v3 | C1 | 1->4 | P004,P005,P008 | - | 0/2 -> 0/7 | 0->0 | 79->85 | 207 | 0/20/78 | 93.5 |
| petstore-v3 | C2 | 1->4 | P002,P005,P008 | - | 0/2 -> 0/2 | 0->0 | 79->91 | 196 | 0/0/23 | 88.5 |

| cond | trials | principles improved | regressions (trials with) | passed before->after (sum) | Spectral example errors introduced (net) | Spectral error delta | warn delta | Vacuum score delta sum | breaking changes (trials with) | placeholder hits | texts in dup groups | cost USD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | 7 (+0 failed) | 0 | 0 (0) | 4->4 | 0 (-4) | -5 | -10 | 0 | 19 (2) | 0 | 0 | 0.48 |
| C1 | 7 (+0 failed) | 15 | 0 (0) | 4->19 | 0 (-4) | -21 | 8 | 31 | 357 (6) | 0 | 20 | 1.69 |
| C2 | 7 (+0 failed) | 15 | 0 (0) | 4->19 | 0 (0) | -8 | 5 | 37 | 308 (5) | 1 | 0 | 2.01 |
