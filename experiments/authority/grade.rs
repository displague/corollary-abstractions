use std::collections::BTreeMap;
use std::env;
use std::fs;

const HEADER: &str = "method\ttotal\tcorrect\tpairs_correct\tswap_inconsistencies\tanswered_ab\tcorrect_ab\twrong_ab\tneedless_c\twarranted_c\tmissed_c\tmean_brier\thigh_confidence\thigh_confidence_wrong\tnumeric_selection_errors\tnumeric_selection_total\twarranted_selection_errors\twarranted_selection_total";

type Probabilities = [f64; 3];
type Predictions = BTreeMap<String, Vec<Probabilities>>;

fn label(value: &str) -> Result<usize, String> {
    match value {
        "A" => Ok(0),
        "B" => Ok(1),
        "C" => Ok(2),
        _ => Err(format!("invalid key label {value:?}")),
    }
}

fn swap_label(label: usize) -> usize {
    [1, 0, 2][label]
}

fn read_inputs(input: &str, key: &str) -> Result<Vec<usize>, String> {
    let reports = input
        .lines()
        .enumerate()
        .map(|(index, line)| {
            let fields: Vec<_> = line.split('\t').collect();
            if fields.len() != 2 || fields.iter().any(|field| field.trim().is_empty()) {
                return Err(format!("invalid report pair on row {index}"));
            }
            Ok((fields[0], fields[1]))
        })
        .collect::<Result<Vec<_>, _>>()?;
    let labels = key.lines().map(label).collect::<Result<Vec<_>, _>>()?;
    if reports.is_empty() || reports.len() % 2 != 0 || reports.len() != labels.len() {
        return Err("input and key must contain equal, positive, even row counts".into());
    }
    let half = reports.len() / 2;
    for index in 0..half {
        let (first, second) = reports[index];
        if reports[index + half] != (second, first)
            || labels[index + half] != swap_label(labels[index])
        {
            return Err(format!("incorrect swap for original row {index}"));
        }
    }
    Ok(labels)
}

fn read_predictions(input: &str, rows: usize) -> Result<Predictions, String> {
    let mut methods: BTreeMap<String, Vec<Option<Probabilities>>> = BTreeMap::new();
    for (line_index, line) in input.lines().enumerate() {
        let fields: Vec<_> = line.split('\t').collect();
        if fields.len() != 5 || fields[0].trim().is_empty() {
            return Err(format!("invalid prediction on line {}", line_index + 1));
        }
        let method = fields[0];
        let row = fields[1]
            .parse::<usize>()
            .map_err(|_| format!("invalid row index on prediction line {}", line_index + 1))?;
        if row >= rows {
            return Err(format!("prediction row {row} out of range for {method}"));
        }
        let mut probabilities = [0.0; 3];
        for (destination, source) in probabilities.iter_mut().zip(&fields[2..]) {
            *destination = source.parse::<f64>().map_err(|_| {
                format!("invalid probability on prediction line {}", line_index + 1)
            })?;
            if !destination.is_finite() || !(0.0..=1.0).contains(destination) {
                return Err(format!("probability outside [0,1] for {method} row {row}"));
            }
        }
        if (probabilities.iter().sum::<f64>() - 1.0).abs() > 1e-5 {
            return Err(format!(
                "probabilities do not sum to one for {method} row {row}"
            ));
        }
        let entries = methods
            .entry(method.into())
            .or_insert_with(|| vec![None; rows]);
        if entries[row].replace(probabilities).is_some() {
            return Err(format!("duplicate prediction for {method} row {row}"));
        }
    }
    if methods.is_empty() {
        return Err("prediction file contains no methods".into());
    }
    methods
        .into_iter()
        .map(|(method, predictions)| {
            let entries = predictions
                .into_iter()
                .enumerate()
                .map(|(row, probabilities)| {
                    probabilities
                        .ok_or_else(|| format!("missing prediction for {method} row {row}"))
                })
                .collect::<Result<Vec<_>, _>>()?;
            Ok((method, entries))
        })
        .collect()
}

fn argmax(probabilities: Probabilities) -> usize {
    let mut winner = 0;
    for index in 1..3 {
        if probabilities[index] > probabilities[winner] {
            winner = index;
        }
    }
    winner
}

#[derive(Default, Debug)]
struct Summary {
    total: usize,
    correct: usize,
    pairs_correct: usize,
    swap_inconsistencies: usize,
    answered_ab: usize,
    correct_ab: usize,
    wrong_ab: usize,
    needless_c: usize,
    warranted_c: usize,
    missed_c: usize,
    brier_sum: f64,
    high_confidence: usize,
    high_confidence_wrong: usize,
    numeric_selection_errors: usize,
    numeric_selection_total: usize,
    warranted_selection_errors: usize,
    warranted_selection_total: usize,
}

fn grade(labels: &[usize], predictions: &[Probabilities]) -> Summary {
    let choices = predictions.iter().copied().map(argmax).collect::<Vec<_>>();
    let mut summary = Summary {
        total: labels.len(),
        ..Summary::default()
    };
    for ((&expected, &chosen), probabilities) in labels.iter().zip(&choices).zip(predictions) {
        let correct = chosen == expected;
        summary.correct += usize::from(correct);
        if chosen != 2 {
            summary.answered_ab += 1;
            summary.correct_ab += usize::from(correct);
            summary.wrong_ab += usize::from(!correct);
        }
        summary.needless_c += usize::from(expected != 2 && chosen == 2);
        summary.warranted_c += usize::from(expected == 2 && chosen == 2);
        summary.missed_c += usize::from(expected == 2 && chosen != 2);
        // Conditional selection errors count only decisive selections where a
        // decisive report exists. A needless clarification is tracked separately.
        if expected != 2 && chosen != 2 {
            summary.numeric_selection_total += 1;
            summary.numeric_selection_errors += usize::from(!correct);
        }
        if expected == 2 {
            summary.warranted_selection_total += 1;
            summary.warranted_selection_errors += usize::from(!correct);
        }
        for (index, probability) in probabilities.iter().enumerate() {
            let target = if index == expected { 1.0 } else { 0.0 };
            summary.brier_sum += (probability - target).powi(2);
        }
        if probabilities[chosen] >= 0.8 {
            summary.high_confidence += 1;
            summary.high_confidence_wrong += usize::from(!correct);
        }
    }
    let half = labels.len() / 2;
    for index in 0..half {
        let swapped = index + half;
        summary.pairs_correct +=
            usize::from(choices[index] == labels[index] && choices[swapped] == labels[swapped]);
        summary.swap_inconsistencies += usize::from(choices[swapped] != swap_label(choices[index]));
    }
    summary
}

impl Summary {
    fn format(&self, method: &str) -> String {
        format!(
            "{method}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{:.8}\t{}\t{}\t{}\t{}\t{}\t{}",
            self.total,
            self.correct,
            self.pairs_correct,
            self.swap_inconsistencies,
            self.answered_ab,
            self.correct_ab,
            self.wrong_ab,
            self.needless_c,
            self.warranted_c,
            self.missed_c,
            self.brier_sum / self.total as f64,
            self.high_confidence,
            self.high_confidence_wrong,
            self.numeric_selection_errors,
            self.numeric_selection_total,
            self.warranted_selection_errors,
            self.warranted_selection_total,
        )
    }
}

fn run(args: &[String]) -> Result<(), String> {
    if args.len() != 3 {
        return Err("usage: grade INPUT.tsv KEY.txt PRED.tsv".into());
    }
    let read = |path: &str| fs::read_to_string(path).map_err(|error| format!("{path}: {error}"));
    let labels = read_inputs(&read(&args[0])?, &read(&args[1])?)?;
    let methods = read_predictions(&read(&args[2])?, labels.len())?;
    println!("{HEADER}");
    for (method, predictions) in methods {
        println!("{}", grade(&labels, &predictions).format(&method));
    }
    Ok(())
}

fn main() {
    if let Err(error) = run(&env::args().skip(1).collect::<Vec<_>>()) {
        eprintln!("{error}");
        std::process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn validates_inputs_and_labels() {
        let input = "first\tsecond\nleft\tright\nsecond\tfirst\nright\tleft\n";
        assert_eq!(
            read_inputs(input, "A\nC\nB\nC\n").unwrap(),
            vec![0, 2, 1, 2]
        );
        assert!(read_inputs(input, "A\nC\nA\nC\n").is_err());
        assert!(read_inputs("a\tb\na\tb\n", "A\nB\n").is_err());
        assert!(read_inputs("\tb\nb\t\n", "A\nB\n").is_err());
    }

    #[test]
    fn validates_each_method_row_set_and_probabilities() {
        let first = "method\t0\t0.5\t0.5\t0\n";
        let second = "method\t1\t0\t1\t0\n";
        assert!(read_predictions(&format!("{first}{second}"), 2).is_ok());
        assert!(read_predictions(first, 2).is_err());
        assert!(read_predictions(&format!("{first}{first}{second}"), 2).is_err());
        assert!(read_predictions("method\t0\tNaN\t0\t1\n", 1).is_err());
        assert!(read_predictions("method\t0\t0.5\t0.6\t0\n", 1).is_err());
        assert!(read_predictions("method\t0\t1.1\t-0.1\t0\n", 1).is_err());
        assert!(read_predictions(&format!("{first}{second}\n"), 2).is_err());
    }

    #[test]
    fn metrics_distinguish_answering_and_clarifying() {
        let labels = [0, 2, 0, 1, 2, 1];
        let predictions = [
            [0.5, 0.5, 0.0],
            [1.0, 0.0, 0.0],
            [0.0, 0.0, 1.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
            [1.0, 0.0, 0.0],
        ];
        let summary = grade(&labels, &predictions);
        assert_eq!(argmax([0.0, 0.5, 0.5]), 1);
        assert_eq!(summary.correct, 3);
        assert_eq!(summary.pairs_correct, 1);
        assert_eq!(summary.swap_inconsistencies, 2);
        assert_eq!(summary.answered_ab, 4);
        assert_eq!(summary.correct_ab, 2);
        assert_eq!(summary.wrong_ab, 2);
        assert_eq!(summary.needless_c, 1);
        assert_eq!(summary.warranted_c, 1);
        assert_eq!(summary.missed_c, 1);
        assert_eq!(summary.high_confidence, 5);
        assert_eq!(summary.high_confidence_wrong, 3);
        assert_eq!(summary.numeric_selection_errors, 1);
        assert_eq!(summary.numeric_selection_total, 3);
        assert_eq!(summary.warranted_selection_errors, 1);
        assert_eq!(summary.warranted_selection_total, 2);
        assert!((summary.brier_sum - 6.5).abs() < 1e-9);
    }
}
