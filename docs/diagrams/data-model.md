# Data model diagram

The tables as they are in `backend/app/models.py`. A short explanation is in `docs/design.md`.

```mermaid
erDiagram
  users ||--o{ sessions : "login token"
  users ||--o{ crafts : writes
  crafts ||--o| craft_locations : "pin or area"
  users ||--o| admins : "admin row, if any"
  users ||--o{ vocabulary : "may propose"
  users ||--o{ favorites : marks
  users ||--o{ reports : files
  crafts ||--o{ favorites : "saved on"
  crafts ||--o{ reports : "filed on"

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
    string location_text
    float latitude
    float longitude
    string image_url
  }
  craft_locations {
    int craft_id
    string mode
    float radius_km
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

`crafts.status` is `published`, `draft`, or `hidden`. A draft is that field on the same row, and so is a post an admin has hidden. `vocabulary.status` is `official`, `pending`, or `rejected`. The counter is a single row (id 1) for the orange API button. It is not site analytics. An open report is a row in `reports`. Dismissing or hiding deletes the row. There is no status column on `reports`. `craft_locations.mode` is `pin` or `area`. `radius_km` is only set for an area. A craft with no row there, and with latitude and longitude, is shown as a pin. ADR 010.
