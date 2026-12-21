CREATE TABLE `checks` (
	`job` text PRIMARY KEY NOT NULL,
	`checked` text NOT NULL,
	`report` text NOT NULL
);

CREATE TABLE `editions` (
	`id` integer PRIMARY KEY AUTOINCREMENT NOT NULL,
	`story` text NOT NULL,
	`digest` text NOT NULL,
	acquired text NOT NULL,
	snapshot text,
	`contents` text NOT NULL
);

CREATE UNIQUE INDEX `one_copy` ON `editions` (`story`,`digest`);
CREATE TABLE `newsroom` (
	`singleton` integer PRIMARY KEY NOT NULL,
	`job` text NOT NULL,
	`lease_until` integer NOT NULL,
	`next_allowed` integer NOT NULL,
	`outcome` text,
	CONSTRAINT "only_newsroom" CHECK("newsroom"."singleton"=1)
);
