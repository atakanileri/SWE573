# Data model diagram

The tables as they are in `backend/app/models.py`. A short explanation is in `docs/design.md`.

```mermaid
erDiagram
  users ||--o{ sessions : "login token"
  users ||--o| email_verifications : "pending until the link is opened"
  users ||--o{ crafts : writes
  crafts ||--o| craft_locations : "pin or area"
  users ||--o| admins : "admin row, if any"
  users ||--o{ vocabulary : "may propose"
  users ||--o{ favorites : marks
  users ||--o{ reports : files
  users ||--o{ craft_stories : writes
  users ||--o{ craft_comments : writes
  crafts ||--o{ favorites : "saved on"
  crafts ||--o{ reports : "filed on"
  crafts ||--o| craft_details : "size, pattern, video"
  crafts ||--o{ craft_parts : "optional pieces"
  crafts ||--o{ craft_category_fields : "optional category answers"
  crafts ||--o{ craft_stories : "stories on"
  crafts ||--o{ craft_comments : "comments on"
  crafts ||--o{ craft_images : "photos, cover first"

  craft_parts {
    int craft_id
    int position
    string name
    string material
    string color
    string details
  }

  users {
    int id
    string email
    string display_name
    string password_hash
    bool email_verified
  }
  email_verifications {
    int user_id
    string token_hash
    datetime expires_at
    datetime verified_at
    datetime sent_at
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
    float latitude
    float longitude
    string image_url
  }
  craft_locations {
    int craft_id
    string mode
    float radius_km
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
  craft_category_fields {
    int craft_id
    string field_key
    string value
  }
  craft_images {
    int craft_id
    int position
    string content_type
    bytes data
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
  craft_stories {
    int craft_id
    int author_id
    string body
    datetime created_at
  }
  craft_comments {
    int craft_id
    int author_id
    string body
    datetime created_at
  }
  visits {
    string path
    datetime created_at
  }
  counter {
    int id
    int value
  }
```

`crafts.status` is `published`, `draft`, or `hidden`. A draft is that field on the same row, and so is a post an admin has hidden. `vocabulary.status` is `official`, `pending`, or `rejected`. The counter is a single row (id 1) for the old demo API button. It is not site analytics. A visit is a row in `visits`: a short page name and a time, with no IP address and no user id. An open report is a row in `reports`. Dismissing or hiding deletes the row. There is no status column on `reports`. `craft_images.data` holds the photo bytes. `position` 0 is the cover. `crafts.image_url` is the older optional link, used when a post has no row in `craft_images`. See `docs/adr/011-craft-images.md`.

`craft_category_fields` holds the optional answers for one category, one row per filled field (`field_key`, `value`). Empty answers are not stored. Deleting the post deletes the rows. ADR 016.

`craft_details` is optional and there is at most one row per craft. A post from before that table has no row. The page then shows `crafts.dimensions`, the old text. A new post still writes a short line into that column, such as `120 × 180 cm`. Height, width, depth, diameter, the unit, the pattern, and the YouTube link are the columns on `craft_details`. ADR 013.

`craft_parts` is optional and there is one row per piece. The columns are `name`, `material`, `color`, `details`, and `position`. No rows means the craft is one piece. ADR 015.

`craft_stories` and `craft_comments` are flat lists on a published post. A story is one person's own experience with that craft, or a similar one. A comment is an ordinary note. Neither table has a parent id, so there are no replies. The author's backstory stays a column on `crafts`. Deleting the post deletes the rows in both tables. ADR 012.

`craft_locations.mode` is `pin` or `area`. `radius_km` is only set for an area. A craft with no row there, and with latitude and longitude, is shown as a pin. ADR 014.

`email_verifications` is one row per account that registered after the email check. `token_hash` is the SHA-256 of the link token. `verified_at` is empty until the link is opened. `sent_at` is the resend limit. A user with no row here is already verified. `users.email_verified` is the old column. Login does not read it. ADR 017.
