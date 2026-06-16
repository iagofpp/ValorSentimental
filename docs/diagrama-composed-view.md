```mermaid
graph TD
    CV["ChatView.vue\n«composite view»"]

    AH["AppHero.vue\n«component»"]
    MF["MessageFeed.vue\n«component»"]
    MC["MessageComposer.vue\n«component»"]

    CV -->|"username, historyCount"| AH
    CV -->|"messages, input, estrategia..."| MF
    MF -->|"input, loading, estrategia"| MC

    AH -. "@show-history" .-> CV
    MF -. "@mark-viewed, @analyze, @update:input" .-> CV
    MC -. "@analyze, @update:input, @update:estrategia" .-> MF

    style CV fill:#4a90d9,color:#fff,stroke:#2c5f8a
    style AH fill:#2ecc71,color:#fff,stroke:#1a8a4a
    style MF fill:#2ecc71,color:#fff,stroke:#1a8a4a
    style MC fill:#27ae60,color:#fff,stroke:#1a6a3a
```
