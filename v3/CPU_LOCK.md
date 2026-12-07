V3 offline CPU replication locked before running.
Original protocol commit dce29ef. Same model revision, qualified adapter, FP32, fixtures, sites, all donor arms, and gate. Hardware changes to the Intel N100 with two PyTorch threads, using CPU random draws from the same numerical seed. The GPU job uses an independent device RNG. The execution is low priority and capped at 110 minutes. Partial families are retained without a gate verdict.
Base weights SHA-256 04b1c301231dd422b8860db31311ab2721511346a32cb1e079c4c4e5f1fe4696.
CPU runner SHA-256 c5e962e45d47fb7592f61c2870ebf5bd0231e7eb4b1716d9103832edc67656f7.
