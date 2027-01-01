//! What day it is, and what day it will be. The time comes from this computer,
//! and every date is worked out, never recalled.
use crate::phrase::{Word, any};

pub(crate) const DAYS: [&str; 7] = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
pub(crate) const MONTHS: [&str; 12] = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct Now {
    /// Days since 1 January 1970.
    day: i64,
    minute: u32,
}

/// Year, month and day to days, by Howard Hinnant's method.
fn days(y: i64, m: i64, d: i64) -> i64 {
    let y = if m <= 2 { y - 1 } else { y };
    let era = y.div_euclid(400);
    let (of_era, of_year) = (y - era * 400, (153 * (if m > 2 { m - 3 } else { m + 9 }) + 2) / 5 + d - 1);
    era * 146_097 + of_era * 365 + of_era / 4 - of_era / 100 + of_year - 719_468
}

fn date(day: i64) -> (i64, usize, i64) {
    let z = day + 719_468;
    let era = z.div_euclid(146_097);
    let e = z - era * 146_097;
    let y = (e - e / 1460 + e / 36_524 - e / 146_096) / 365;
    let of_year = e - (365 * y + y / 4 - y / 100);
    let p = (5 * of_year + 2) / 153;
    let m = if p < 10 { p + 3 } else { p - 9 };
    (y + era * 400 + i64::from(m <= 2), m as usize, of_year - (153 * p + 2) / 5 + 1)
}

fn spoken(day: i64) -> String {
    let (y, m, d) = date(day);
    format!("{}, {d} {} {y}", DAYS[(day + 3).rem_euclid(7) as usize], MONTHS[m - 1])
}

#[cfg(windows)]
fn local() -> Option<Now> {
    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn GetLocalTime(time: *mut [u16; 8]);
    }
    let mut t = [0u16; 8];
    // SAFETY: SYSTEMTIME is eight 16-bit numbers, and the call only fills them.
    unsafe { GetLocalTime(&raw mut t) };
    Some(Now { day: days(t[0].into(), t[1].into(), t[3].into()), minute: u32::from(t[4]) * 60 + u32::from(t[5]) })
}

/// Elsewhere the time is that of Greenwich.
#[cfg(not(windows))]
fn local() -> Option<Now> {
    let s = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).ok()?.as_secs();
    Some(Now { day: (s / 86_400) as i64, minute: (s % 86_400 / 60) as u32 })
}

pub(crate) fn now() -> Option<Now> {
    local()
}

const PLAIN: &[&str] = &["what", "whats", "which", "is", "it", "the", "day", "date", "today", "todays", "today's", "current", "now", "right", "of", "week", "do", "you", "know", "tell", "me", "can", "could", "this", "month", "year", "exact", "exactly", "day's"];

pub(crate) fn today() -> Option<String> {
    now().map(|n| spoken(n.day))
}

/// What a question about the day or the time comes to. `going_on` is a bare
/// "yesterday?" or "next week?" after another date.
pub(crate) fn hear(w: &[Word], now: Now) -> Option<String> {
    let k: Vec<&str> = w.iter().map(|w| w.key.as_str()).filter(|k| !matches!(*k, "," | "please" | "so" | "and" | "ok" | "okay" | "then" | "hey" | "again")).collect();
    let text = k.join(" ");
    let has = |x: &str| k.contains(&x);
    if k.is_empty() || k.len() > 12 || ["my", "your", "his", "her", "our", "their"].iter().any(|x| has(x)) {
        return None;
    }
    if any(&["what time is it ?now ?right ?exactly ?there", "what is the ?current ?exact time ?now ?right", "?do|can|could ?you have|know|tell ?me ?what ?the time ?is ?it", "what|whats time|hour ?is ?it", "whats the time"], w).is_some() {
        let (h, m) = (now.minute / 60, now.minute % 60);
        let at = if cfg!(windows) { "" } else { " in Greenwich" };
        return Some(format!("It's {h}:{m:02}{at}, by this computer's clock."));
    }
    let (y, m, d) = date(now.day);
    // "How many days until Christmas?"
    if let Some(f) = any(&["how many|much days|weeks|longer|long ?is ?are ?there ?it ?left until|till|to|before *", "how long ?is ?it until|till *", "how many days ?are ?there ?left in the|this year"], w) {
        let (to, name) = match f.first() {
            None => (days(y, 12, 31), "the end of the year".to_owned()),
            Some(f) => {
                let (to, _) = named(f, now.day)?;
                (to, spoken(to))
            }
        };
        let n = to - now.day;
        return Some(format!("{n} {}, to {name}.", if n == 1 { "day" } else { "days" }));
    }
    let asks = has("what") || has("which") || has("when") || has("whats") || text.contains("date") || k.len() <= 4;
    if !asks || has("if") || k.iter().any(|k| DAYS.iter().any(|d| d.eq_ignore_ascii_case(k))) {
        return None;
    }
    if any(&["what|which year is|was ?it ?this ?now", "what is the ?current year"], w).is_some() {
        return Some(format!("It's {y}."));
    }
    if any(&["what|which month is ?it ?this ?now", "what is the ?current month"], w).is_some() {
        return Some(format!("It's {} {y}.", MONTHS[m - 1]));
    }
    let dated = has("day") || has("date") || has("days");
    let by = match k[..] {
        ["tomorrow"] | ["what", "about", "tomorrow"] => 1,
        ["yesterday"] | ["what", "about", "yesterday"] => -1,
        ["next", "week"] | ["what", "about", "next", "week"] | ["in", "a", "week"] => 7,
        ["last", "week"] => -7,
        _ if !dated => return None,
        _ if text.contains("day after tomorrow") => 2,
        _ if text.contains("day before yesterday") => -2,
        _ if has("tomorrow") => 1,
        _ if has("yesterday") => -1,
        _ if text.contains("next week") || text.contains("a week from") => 7,
        _ if text.contains("last week") || text.contains("a week ago") => -7,
        _ => match k.iter().position(|k| matches!(*k, "days" | "weeks")).and_then(|i| Some((i, k.get(i.checked_sub(1)?)?.parse::<i64>().ok()?))) {
            // "Rows after 20 days?" is about the rows.
            Some((i, n)) if k.iter().enumerate().all(|(j, k)| j + 1 == i || j == i || PLAIN.contains(k) || matches!(*k, "in" | "from" | "ago" | "after" | "will" | "be" | "was")) => {
                let n = if k[i] == "weeks" { n.checked_mul(7)? } else { n };
                if has("ago") { -n } else { n }
            }
            Some(_) => return None,
            None => {
                // "What day was 4 July 1976?"
                if let Some(f) = any(&["what|which day ?of ?the ?week is|was|will|does|did *"], w)
                    && let Some((to, _)) = named(f[0], now.day)
                {
                    return Some(format!("{}.", spoken(to)));
                }
                if !k.iter().all(|k| PLAIN.contains(k)) {
                    return None;
                }
                let _ = d;
                0
            }
        },
    };
    let day = now.day.checked_add(by).filter(|_| by.abs() < 1_000_000)?;
    let when = match by {
        0 => "Today is".to_owned(),
        1 => "Tomorrow is".into(),
        -1 => "Yesterday was".into(),
        7 => "A week from today is".into(),
        b if b > 0 => "That will be".into(),
        _ => "That was".into(),
    };
    Some(format!("{when} {}.", spoken(day)))
}

/// "4 July 1976", "Christmas": the day, and whether the year was said.
fn named(w: &[Word], today: i64) -> Option<(i64, bool)> {
    let k: Vec<&str> = w.iter().map(|w| w.key.as_str()).filter(|k| !matches!(*k, "the" | "," | "of" | "on" | "be" | "fall" | "next")).collect();
    let (m, d, y) = match k[..] {
        ["christmas"] | ["christmas", "day"] | ["xmas"] => (12, 25, None),
        ["christmas", "eve"] => (12, 24, None),
        ["new", "year"] | ["new", "years"] | ["new", "year's"] | ["new", "years" | "year's", "day"] => (1, 1, None),
        ["new", "year's" | "years", "eve"] => (12, 31, None),
        ["halloween"] => (10, 31, None),
        ["valentines" | "valentine's", "day"] => (2, 14, None),
        _ => {
            let m = k.iter().find_map(|k| MONTHS.iter().position(|m| m.eq_ignore_ascii_case(k)))? as i64 + 1;
            let n: Vec<i64> = k.iter().filter_map(|k| k.trim_end_matches(|c: char| c.is_ascii_alphabetic()).parse().ok()).collect();
            let d = *n.iter().find(|n| **n <= 31)?;
            if k.len() != 1 + n.len() {
                return None;
            }
            (m, d, n.into_iter().find(|n| *n > 31))
        }
    };
    let year = y.unwrap_or(date(today).0);
    let mut to = days(year, m, d);
    (date(to).2 == d && d > 0).then_some(())?;
    if y.is_none() && to < today {
        to = days(year + 1, m, d);
    }
    Some((to, y.is_some()))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::phrase::sentences;

    #[test]
    fn dates_go_there_and_back() {
        for day in (-200_000..200_000).step_by(37) {
            let (y, m, d) = date(day);
            assert_eq!(days(y, m as i64, d), day);
        }
        assert_eq!(spoken(0), "Thursday, 1 January 1970");
    }

    #[test]
    fn days_are_counted_from_today() {
        let now = Now { day: days(2024, 2, 28), minute: 605 };
        let says = |t: &str| hear(&sentences(t)[0].0, now).unwrap_or_default();
        for (asked, answer) in [
            ("What day is it?", "Today is Wednesday, 28 February 2024."),
            ("So what day is tomorrow?", "Tomorrow is Thursday, 29 February 2024."),
            ("yesterday?", "Yesterday was Tuesday, 27 February 2024."),
            ("next week?", "A week from today is Wednesday, 6 March 2024."),
            ("What's the date in 2 days?", "That will be Friday, 1 March 2024."),
            ("what time is it", "It's 10:05, by this computer's clock."),
            ("What day was 4 July 1976?", "Sunday, 4 July 1976."),
            ("what year is it", "It's 2024."),
            ("How was your day?", ""),
            ("What did I do yesterday?", ""),
            ("What is the best day of the week?", ""),
        ] {
            let said = says(asked);
            if cfg!(windows) || !asked.contains("time") {
                assert_eq!(said, answer, "{asked}");
            }
        }
        assert!(says("How many days until Christmas?").starts_with("301 days"));
    }
}
