# Data model diagram

The tables as they are in `backend/app/models.py`. A short explanation is in `docs/design.md`.

```mermaid
erDiagram
  users ||--o{ sessions : "login token"
  users ||--o{ crafts : writes
  users ||--o| admins : "admin row, if any"
  users ||--o{ vocabulary : "may propose"
  users ||--o{ favorites : marks
  users ||--o{ reports : files
  crafts ||--o{ favorites : "saved on"
  crafts ||--o{ reports : "filed on"
  crafts ||--o| craft_details : "size, pattern, video"

  users {
    int id
    string email
    string display_name
    string password_hash
    bool email_verified
  }
  sessions {
    string token
    datetime expires_at
  }
  crafts {
    string title
    string status
    string category
    json tags
    string dimensions
    string location_text
    string image_url
  }
  craft_details {
    float height
    float width
    float depth
    float diameter
    string unit
    string pattern
    string youtube_url
  }
  vocabulary {
    string kind
    string name
    string name_key
    string status
  }
  admins {
    int user_id
  }
  favorites {
    int user_id
    int craft_id
  }
  reports {
    string reason
    string details
  }
  counter {
    int id
    int value
  }
```

`crafts.status` is `published`, `draft`, or `hidden`. A draft is that field on the same row, and so is a post an admin has hidden. `vocabulary.status` is `official`, `pending`, or `rejected`. The counter is a single row (id 1) for the orange API button. It is not site analytics. An open report is a row in `reports`. Dismissing or hiding deletes the row. There is no status column on `reports`.

`craft_details` is optional and there is at most one row per craft. A post from before that table has no row. The page then shows `crafts.dimensions`, the old text. A new post still writes a short line into that column, such as `120 × 180 cm`. Height, width, depth, diameter, the unit, the pattern, and the YouTube link are the columns on `craft_details`. ADR 010.
