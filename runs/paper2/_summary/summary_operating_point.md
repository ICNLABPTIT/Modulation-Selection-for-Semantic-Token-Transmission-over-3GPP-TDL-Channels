# Operating-Point Pareto Summary
Generated: 2026-05-29 14:29

## Variants
  - D6_tdlA_ds300
  - D6_tdlC_ds100
  - D6_tdlC_ds300

## Pareto table (SNR=10 dB reference point)

| variant | snr_db | n_seeds | accuracy_mean | accuracy_std | macro_f1_mean | macro_f1_std | ber_mean | ber_std | ier_mean | ier_std | loss_total_mean | loss_total_std | source_bits_mean | source_bits_std | coded_bits_mean | coded_bits_std | channel_symbols_mean | channel_symbols_std | bits_per_sym_mean | bits_per_sym_std | repetition_mean | repetition_std | acc_per_100_sym_mean | acc_per_100_sym_std | f1_per_100_sym_mean | f1_per_100_sym_std | modulation |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D6_tdlA_ds300 | 10.0 | 3 | 0.759781 | 0.018974 | 0.715083 | 0.012169 | 0.052551 | 0.000332 | 0.223351 | 0.001719 | 1.270557 | 0.138321 | 192.0 | 0.0 | 192.0 | 0.0 | 96.0 | 0.0 | 2.0 | 0.0 | 1.0 | 0.0 | 0.79144 | 0.019763 | 0.74488 | 0.012676 | qpsk |
| D6_tdlC_ds100 **(ref)** | 10.0 | 3 | 0.758998 | 0.0251 | 0.714674 | 0.023903 | 0.027124 | 0.000523 | 0.149771 | 0.001881 | 1.27793 | 0.100518 | 192.0 | 0.0 | 192.0 | 0.0 | 96.0 | 0.0 | 2.0 | 0.0 | 1.0 | 0.0 | 0.790623 | 0.026146 | 0.74445 | 0.024901 | qpsk |
| D6_tdlC_ds300 | 10.0 | 3 | 0.740219 | 0.012046 | 0.688468 | 0.01855 | 0.047443 | 0.002336 | 0.214559 | 0.006727 | 1.311827 | 0.072836 | 192.0 | 0.0 | 192.0 | 0.0 | 96.0 | 0.0 | 2.0 | 0.0 | 1.0 | 0.0 | 0.771063 | 0.012547 | 0.717153 | 0.01932 | qpsk |

## Ranking by acc_per_100_sym (higher = more efficient)

  1. D6_tdlA_ds300: acc=0.759781, sym=96.0, eff=0.79144
  2. D6_tdlC_ds100: acc=0.758998, sym=96.0, eff=0.790623
  3. D6_tdlC_ds300: acc=0.740219, sym=96.0, eff=0.771063