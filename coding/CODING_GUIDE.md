# Coding guide (coder 1)

Fill in `coding_sheet_coder1.csv`, one row per packet. Code only from the packet text. Do not look up the event.
Do not open `packet_key.csv` until your coding is locked (codebook §10).

| Column | Values | Rule (codebook §1.1 and §5) |
|---|---|---|
| `conduct_type` | `REL` `AFFAIR` `HARASS` `POLICY` `CRIME` `SUBST` `VIRAL` | Main type of the leader's conduct |
| `conduct_type_2` | same codes, or blank | A second type, if one clearly applies |
| `conduct_unspecified` | 0 / 1 | 1 if the conduct is never described (then `conduct_type` = `POLICY`) |
| `severity` | 1 / 2 / 3 / 4 | Highest status reported in this packet: 1 embarrassing only; 2 company-policy violation; 3 civil allegation or lawsuit; 4 criminal allegation, arrest or charge |
| `credibility` | `named` / `documented` / `anonymous` | Named sources; documents, filings or video; or anonymous sources only |
| `firm_response` | `deny` / `acknowledge` / `investigate` / `none` | The firm's response as shown in the packet |
| `comment` | free text | Anything unclear; note it if you think you recognise the case |

`[LEADER]` is the person whose conduct is reported. `[COMPANY]` is their firm (or one of its brands or units).
`[PERSON]` and `[OTHER COMPANY]` are other people and firms.
