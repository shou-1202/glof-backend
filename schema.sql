--
-- PostgreSQL database dump
--

\restrict bICbgNO3wKDwEVP7IJSNlN7NRa4C0M8YxZEkcAasyjzLJLK6yYTj7hdVeSp6JCs

-- Dumped from database version 19.0
-- Dumped by pg_dump version 19.0

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: hazard_results; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.hazard_results (
    run_id text NOT NULL,
    glof_level text NOT NULL,
    level_index integer NOT NULL,
    message text,
    params jsonb,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT hazard_results_level_index_check CHECK (((level_index >= 1) AND (level_index <= 5)))
);


ALTER TABLE public.hazard_results OWNER TO postgres;

--
-- Name: jobs; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.jobs (
    id integer NOT NULL,
    run_id text NOT NULL,
    step text NOT NULL,
    status text DEFAULT 'queued'::text NOT NULL,
    progress integer DEFAULT 0 NOT NULL,
    step_label text,
    params jsonb,
    error text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    finished_at timestamp with time zone,
    CONSTRAINT jobs_progress_check CHECK (((progress >= 0) AND (progress <= 100))),
    CONSTRAINT jobs_status_check CHECK ((status = ANY (ARRAY['queued'::text, 'running'::text, 'done'::text, 'failed'::text])))
);


ALTER TABLE public.jobs OWNER TO postgres;

--
-- Name: jobs_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.jobs ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.jobs_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: lakes; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.lakes (
    id integer NOT NULL,
    name text NOT NULL,
    latitude double precision,
    longitude double precision,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    min_lon double precision,
    max_lon double precision,
    min_lat double precision,
    max_lat double precision
);


ALTER TABLE public.lakes OWNER TO postgres;

--
-- Name: lakes_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.lakes ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.lakes_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: model_results; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.model_results (
    id integer NOT NULL,
    run_id text NOT NULL,
    model text NOT NULL,
    obs_date date NOT NULL,
    accuracy double precision,
    macro_f1 double precision,
    f1 jsonb,
    confusion jsonb,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.model_results OWNER TO postgres;

--
-- Name: model_results_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.model_results ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.model_results_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: morphometry; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.morphometry (
    run_id text NOT NULL,
    w_id integer NOT NULL,
    zone text NOT NULL,
    area_sqkm double precision,
    perimeter_m double precision,
    relief_m double precision,
    basin_length_m double precision,
    hi double precision,
    csi double precision,
    rr double precision,
    mrn double precision,
    tri double precision,
    bff double precision,
    cci double precision,
    hazard_level text,
    CONSTRAINT morphometry_zone_check CHECK ((zone = ANY (ARRAY['Lake'::text, 'Glacier watershed'::text, 'Lower catchment'::text])))
);


ALTER TABLE public.morphometry OWNER TO postgres;

--
-- Name: outputs; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.outputs (
    id integer NOT NULL,
    run_id text NOT NULL,
    job_id integer,
    step text NOT NULL,
    kind text NOT NULL,
    label text,
    obs_date date,
    file_path text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT outputs_kind_check CHECK ((kind = ANY (ARRAY['map'::text, 'excel'::text, 'model'::text, 'table'::text, 'vector'::text])))
);


ALTER TABLE public.outputs OWNER TO postgres;

--
-- Name: outputs_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.outputs ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.outputs_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: runs; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.runs (
    id text NOT NULL,
    lake_id integer NOT NULL,
    parent_run_id text,
    status text DEFAULT 'created'::text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.runs OWNER TO postgres;

--
-- Name: hazard_results hazard_results_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.hazard_results
    ADD CONSTRAINT hazard_results_pkey PRIMARY KEY (run_id);


--
-- Name: jobs jobs_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.jobs
    ADD CONSTRAINT jobs_pkey PRIMARY KEY (id);


--
-- Name: lakes lakes_name_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.lakes
    ADD CONSTRAINT lakes_name_key UNIQUE (name);


--
-- Name: lakes lakes_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.lakes
    ADD CONSTRAINT lakes_pkey PRIMARY KEY (id);


--
-- Name: model_results model_results_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.model_results
    ADD CONSTRAINT model_results_pkey PRIMARY KEY (id);


--
-- Name: model_results model_results_run_id_model_obs_date_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.model_results
    ADD CONSTRAINT model_results_run_id_model_obs_date_key UNIQUE (run_id, model, obs_date);


--
-- Name: morphometry morphometry_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.morphometry
    ADD CONSTRAINT morphometry_pkey PRIMARY KEY (run_id, w_id);


--
-- Name: outputs outputs_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.outputs
    ADD CONSTRAINT outputs_pkey PRIMARY KEY (id);


--
-- Name: runs runs_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.runs
    ADD CONSTRAINT runs_pkey PRIMARY KEY (id);


--
-- Name: idx_jobs_run; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX idx_jobs_run ON public.jobs USING btree (run_id);


--
-- Name: idx_outputs_run_step; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX idx_outputs_run_step ON public.outputs USING btree (run_id, step);


--
-- Name: idx_runs_lake_created; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX idx_runs_lake_created ON public.runs USING btree (lake_id, created_at DESC);


--
-- Name: hazard_results hazard_results_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.hazard_results
    ADD CONSTRAINT hazard_results_run_id_fkey FOREIGN KEY (run_id) REFERENCES public.runs(id) ON DELETE CASCADE;


--
-- Name: jobs jobs_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.jobs
    ADD CONSTRAINT jobs_run_id_fkey FOREIGN KEY (run_id) REFERENCES public.runs(id) ON DELETE CASCADE;


--
-- Name: model_results model_results_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.model_results
    ADD CONSTRAINT model_results_run_id_fkey FOREIGN KEY (run_id) REFERENCES public.runs(id) ON DELETE CASCADE;


--
-- Name: morphometry morphometry_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.morphometry
    ADD CONSTRAINT morphometry_run_id_fkey FOREIGN KEY (run_id) REFERENCES public.runs(id) ON DELETE CASCADE;


--
-- Name: outputs outputs_job_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.outputs
    ADD CONSTRAINT outputs_job_id_fkey FOREIGN KEY (job_id) REFERENCES public.jobs(id) ON DELETE SET NULL;


--
-- Name: outputs outputs_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.outputs
    ADD CONSTRAINT outputs_run_id_fkey FOREIGN KEY (run_id) REFERENCES public.runs(id) ON DELETE CASCADE;


--
-- Name: runs runs_lake_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.runs
    ADD CONSTRAINT runs_lake_id_fkey FOREIGN KEY (lake_id) REFERENCES public.lakes(id) ON DELETE RESTRICT;


--
-- Name: runs runs_parent_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.runs
    ADD CONSTRAINT runs_parent_run_id_fkey FOREIGN KEY (parent_run_id) REFERENCES public.runs(id) ON DELETE SET NULL;


--
-- PostgreSQL database dump complete
--

\unrestrict bICbgNO3wKDwEVP7IJSNlN7NRa4C0M8YxZEkcAasyjzLJLK6yYTj7hdVeSp6JCs

