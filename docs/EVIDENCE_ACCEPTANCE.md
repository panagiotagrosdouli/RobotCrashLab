# Evidence acceptance gates

A mission report is necessary but insufficient. The independent evidence checker reads finalized ROS bag metadata, verifies storage file existence and positive message counts for all required topics, and checks mission outcomes. For navigation it also verifies the genuine video metadata, map/report files, clean/fault distinction, Nav2 action result and observed gate behavior. It records SHA-256 digests of available evidence files. Failed or incomplete missions produce a failed receipt rather than an invented result.

The process helper uses exec to ensure the actual ROS bag, recorder and relay processes receive SIGINT, followed by bounded escalation on failure. Forced termination is treated as an evidence failure.

These checks do not prove video content, bag message semantics, clock synchronization, collision-free motion or general algorithm superiority. Full independent bag replay and contact monitoring remain separate validation gates.
