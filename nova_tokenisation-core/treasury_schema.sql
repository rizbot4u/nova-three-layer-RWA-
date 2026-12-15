--
-- PostgreSQL database dump
--

\restrict cK5QfzXIuscGvNuafe7qvF43mmqVlrMnp4ac0DWgHgS8gAGAF8pEyRDydplBClx

-- Dumped from database version 18.2
-- Dumped by pg_dump version 18.2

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
-- Name: treasury_cases; Type: TABLE; Schema: public; Owner: nova_user
--

CREATE TABLE public.treasury_cases (
    correlation_id uuid NOT NULL,
    case_type character varying(32) NOT NULL,
    status character varying(32) DEFAULT 'PENDING'::character varying NOT NULL,
    currency character varying(8) NOT NULL,
    notional_amount numeric(18,6) NOT NULL,
    token_amount numeric(18,6) NOT NULL,
    isin_code character varying(12),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    evidence_hash character varying(64),
    anchor_tx_hash character varying(66),
    settlement_tx_hash character varying(66)
);


ALTER TABLE public.treasury_cases OWNER TO nova_user;

--
-- Name: treasury_checkpoints; Type: TABLE; Schema: public; Owner: nova_user
--

CREATE TABLE public.treasury_checkpoints (
    checkpoint_id uuid DEFAULT gen_random_uuid() NOT NULL,
    correlation_id uuid NOT NULL,
    source_system character varying(32) NOT NULL,
    checkpoint_type character varying(32) NOT NULL,
    external_ref character varying(128) NOT NULL,
    observed_value numeric(18,6),
    payload_hash character varying(64) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.treasury_checkpoints OWNER TO nova_user;

--
-- Name: treasury_exceptions; Type: TABLE; Schema: public; Owner: nova_user
--

CREATE TABLE public.treasury_exceptions (
    exception_id uuid DEFAULT gen_random_uuid() NOT NULL,
    correlation_id uuid NOT NULL,
    rule_code character varying(32) NOT NULL,
    severity character varying(16) DEFAULT 'CRITICAL'::character varying NOT NULL,
    details jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.treasury_exceptions OWNER TO nova_user;

--
-- Name: treasury_journal_entries; Type: TABLE; Schema: public; Owner: nova_user
--

CREATE TABLE public.treasury_journal_entries (
    entry_id uuid DEFAULT gen_random_uuid() NOT NULL,
    correlation_id uuid NOT NULL,
    entry_type character varying(16) NOT NULL,
    account character varying(64) NOT NULL,
    amount numeric(18,6) NOT NULL,
    currency character varying(8) NOT NULL,
    external_ref character varying(128) NOT NULL,
    source_system character varying(32) NOT NULL,
    payload_hash character varying(64) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT treasury_journal_entries_entry_type_check CHECK (((entry_type)::text = ANY ((ARRAY['DEBIT'::character varying, 'CREDIT'::character varying])::text[])))
);


ALTER TABLE public.treasury_journal_entries OWNER TO nova_user;

--
-- Name: treasury_cases treasury_cases_pkey; Type: CONSTRAINT; Schema: public; Owner: nova_user
--

ALTER TABLE ONLY public.treasury_cases
    ADD CONSTRAINT treasury_cases_pkey PRIMARY KEY (correlation_id);


--
-- Name: treasury_checkpoints treasury_checkpoints_pkey; Type: CONSTRAINT; Schema: public; Owner: nova_user
--

ALTER TABLE ONLY public.treasury_checkpoints
    ADD CONSTRAINT treasury_checkpoints_pkey PRIMARY KEY (checkpoint_id);


--
-- Name: treasury_checkpoints treasury_checkpoints_source_system_external_ref_key; Type: CONSTRAINT; Schema: public; Owner: nova_user
--

ALTER TABLE ONLY public.treasury_checkpoints
    ADD CONSTRAINT treasury_checkpoints_source_system_external_ref_key UNIQUE (source_system, external_ref);


--
-- Name: treasury_exceptions treasury_exceptions_pkey; Type: CONSTRAINT; Schema: public; Owner: nova_user
--

ALTER TABLE ONLY public.treasury_exceptions
    ADD CONSTRAINT treasury_exceptions_pkey PRIMARY KEY (exception_id);


--
-- Name: treasury_journal_entries treasury_journal_entries_pkey; Type: CONSTRAINT; Schema: public; Owner: nova_user
--

ALTER TABLE ONLY public.treasury_journal_entries
    ADD CONSTRAINT treasury_journal_entries_pkey PRIMARY KEY (entry_id);


--
-- Name: treasury_journal_entries treasury_journal_entries_source_system_external_ref_key; Type: CONSTRAINT; Schema: public; Owner: nova_user
--

ALTER TABLE ONLY public.treasury_journal_entries
    ADD CONSTRAINT treasury_journal_entries_source_system_external_ref_key UNIQUE (source_system, external_ref);


--
-- Name: idx_checkpoints_correlation; Type: INDEX; Schema: public; Owner: nova_user
--

CREATE INDEX idx_checkpoints_correlation ON public.treasury_checkpoints USING btree (correlation_id);


--
-- Name: idx_exceptions_correlation; Type: INDEX; Schema: public; Owner: nova_user
--

CREATE INDEX idx_exceptions_correlation ON public.treasury_exceptions USING btree (correlation_id);


--
-- Name: idx_journal_correlation; Type: INDEX; Schema: public; Owner: nova_user
--

CREATE INDEX idx_journal_correlation ON public.treasury_journal_entries USING btree (correlation_id);


--
-- Name: treasury_checkpoints treasury_checkpoints_correlation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: nova_user
--

ALTER TABLE ONLY public.treasury_checkpoints
    ADD CONSTRAINT treasury_checkpoints_correlation_id_fkey FOREIGN KEY (correlation_id) REFERENCES public.treasury_cases(correlation_id);


--
-- Name: treasury_exceptions treasury_exceptions_correlation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: nova_user
--

ALTER TABLE ONLY public.treasury_exceptions
    ADD CONSTRAINT treasury_exceptions_correlation_id_fkey FOREIGN KEY (correlation_id) REFERENCES public.treasury_cases(correlation_id);


--
-- Name: treasury_journal_entries treasury_journal_entries_correlation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: nova_user
--

ALTER TABLE ONLY public.treasury_journal_entries
    ADD CONSTRAINT treasury_journal_entries_correlation_id_fkey FOREIGN KEY (correlation_id) REFERENCES public.treasury_cases(correlation_id);


--
-- PostgreSQL database dump complete
--

\unrestrict cK5QfzXIuscGvNuafe7qvF43mmqVlrMnp4ac0DWgHgS8gAGAF8pEyRDydplBClx

